"""Small compiled overlay: stock-derived word PIO, native execution trace, and restoration."""
import json,re,struct
from pathlib import Path
from compiler.s760_compile import ROOT,digest
from compiler.s760_diagnostic_build import build
from compiler.s760_diagnostic_disk import extract
from compiler.s760_startup_probe import run_fixture,assert_initialization

def decode(report):
 rows=[]
 for record in report['records']:
  if record['phase']!=2:continue
  b=bytes.fromhex(record['payload_hex']);assert record['test']==110 and len(b) in (34,428,436,444) and b[:8]==b'S76OVL1\0'
  error,calls,restored,size,address,before,after,wave,*values=struct.unpack_from('<13H',b,8)
  assert 0<size<=64 and size%2==0 and 0x1200<=address<=0x3fc0 and wave==0x1000 and calls<=4 and restored in (0,1)
  outputs=values[:4];failed_stage=values[4]
  if record['automatic']==1:
   assert not error and calls==4 and restored==1 and before==after and failed_stage==0
   assert outputs==[((x^0x7601)+0x1234)&65535 for x in (0,0x1234,0xffff,0x7601)]
  else:assert record['automatic']==2 and error
  detail={}
  if len(b)>=428:
   count,index,want,got,valid=struct.unpack_from('<5H',b,34);assert valid in (0,1)
   initial=list(struct.unpack_from('<64H',b,44));expected=list(struct.unpack_from('<64H',b,172));actual=list(struct.unpack_from('<64H',b,300))
   differences=[i for i in range(64) if expected[i]!=actual[i]]
   if valid:
    assert count==len(differences) and index==(differences[0] if differences else 65535)
    if differences:assert (want,got)==(expected[index],actual[index])
   if record['automatic']==1:assert valid and not differences
   detail=dict(snapshot_valid=bool(valid),mismatch_count=count,first_mismatch_index=index,expected_word=want,actual_word=got,initial_words=initial,expected_words=expected,readback_words=actual)
  if len(b)>=436:
   gb,gd,ga,ge=struct.unpack_from('<4H',b,428);assert max(gb,gd,ga)<=255 and ge in (0,1)
   detail['gate']=dict(before=gb,during=gd,after=ga,state_error=ge,contract_met=not ge and gd==(gb&0xf7) and ga==gb)
  if len(b)==444:
   c,cpp,rejected,state=struct.unpack_from('<4H',b,436)
   detail['sdk']=dict(c_calls=c,cpp_calls=cpp,rejected=rejected,state_error=state)
   assert state in (0,1)
   if record['automatic']==1:
    assert (c,cpp,rejected,state)==(3,2,20,0)
    assert detail['gate']['contract_met']
  rows.append(dict(error=error,calls=calls,restored=bool(restored),routine_bytes=size,execution_address=address,wave_word_address=wave,saved_checksum=before,restored_checksum=after,returned_values=outputs,failed_stage=failed_stage,**detail))
 return rows

def init_sequence():
 rows=[[0xc000,0],[0xc002,0],[0xc006,0x60],[0xc004,0],[0xc016,0],[0xc01c,0xdc09],[0xc01e,0x70]]
 for slot in range(32):
  base=slot*16
  for offset,value in [(0x406,0),(0x408,0),(0x40a,5),(0x40c,0),(0x404,0x4000),(0x400,0),(0x402,0x2000)]:rows.extend([[0xc000+base+offset,0],[0xc014,value]])
  rows.extend([[0xc200+base,0],[0xc010,0],[0xc012,0xc800],[0xc602+base,0],[0xc01a,0],[0xc604+base,0],[0xc01a,0]])
 rows.append([0xc006,0x64]);return rows

def execute(work,runtime,mutation=None,existing=None,sdk_wave=False,sdk_source=None):
 work=Path(work);work.mkdir(parents=True,exist_ok=False)
 if existing:
  base=Path(existing);image=base/'S760DIAG.IMG';manifest=json.loads((base/'package.json').read_text())
 else:image,manifest=build(work/'build',runtime,profile='overlay',overlay_mutation=mutation,sdk_wave=sdk_wave,sdk_source=sdk_source)
 sdk_wave=manifest.get('sdk_wave',False)
 if sdk_wave:
  manifest['symbols']['overlay_init_done']=manifest['symbols']['__s760_wave_init_done']
  manifest['symbols']['overlay_word_active']=manifest['symbols']['__s760_wave_word_active']
 arrays={n:1 for n in ['overlay_phase','overlay_stage','overlay_error','overlay_calls','overlay_restored','overlay_exec']}
 arrays['overlay_results']=4;arrays['overlay_failed_stage']=1;arrays['overlay_io_error']=1;arrays['overlay_crt_ready']=1;arrays['overlay_init_done']=1;arrays['overlay_init_state_error']=1;arrays['overlay_word_active']=1
 for n in ('overlay_gate_before','overlay_gate_during','overlay_gate_after','overlay_gate_state_error'):arrays[n]=1
 if sdk_wave:
  arrays.update(wave_sdk_calls=2,wave_sdk_rejected=1,wave_sdk_state_error=1)
 lua=r"""
local wave
local word_active=false;local selector_writes=0;local word_transactions=0;local gate_values={};local ras_high=0;local gate_writes={}
_G.gate_bus=p:install_write_tap(0xf000,0xf001,'gate-context',function(a,d,mask)if p:read_u16(s.overlay_phase)==2 and (p:read_u16(s.overlay_stage)<7 or p:read_u16(s.overlay_stage)==10) and p:read_u16(0x10e)==0x400 and (mask&255)~=0 then gate_writes[#gate_writes+1]=tostring(d&255) end end)
_G.word_phase=p:install_write_tap(s.overlay_word_active,s.overlay_word_active+1,'word-phase',function(a,d,mask)word_active=d==1 end)
_G.word_address=p:install_write_tap(0xc00e,0xc00f,'word-address',function(a,d,mask)if word_active then word_transactions=word_transactions+1;local g=p:read_u8(0xf000);gate_values[g]=(gate_values[g] or 0)+1;if (g&8)~=0 then ras_high=ras_high+1 end end end)
_G.word_selector=p:install_write_tap(0x10e,0x10f,'word-selector',function(a,d,mask)if word_active then selector_writes=selector_writes+1 end end)
local init_active=false;local init_words={}
_G.init_phase=p:install_write_tap(s.overlay_init_done,s.overlay_init_done+1,'init-phase',function(a,d,mask)if d==1 then init_active=true elseif d==4 then init_active=false end end)
_G.init_bus=p:install_write_tap(0xc000,0xc7ff,'init-bus',function(a,d,mask)if init_active then init_words[#init_words+1]='['..a..','..d..']' end end)
local crt_phase=0;local early_crt=0;local active=false;local wave_reads=0;local wave_writes=0
_G.crt_phase=p:install_write_tap(s.overlay_crt_ready,s.overlay_crt_ready+1,'crt-phase',function(a,d,mask)crt_phase=d end)
_G.early_crt=p:install_write_tap(0xe800,0xe81f,'early-crt',function(a,d,mask)if crt_phase==3 then early_crt=early_crt+1 end end)
_G.pio_reads=p:install_read_tap(0xc00a,0xc00b,'pio-r',function(a,d,mask)if active and (mask&0xff00)~=0 then wave_reads=wave_reads+1 end end)
_G.pio_writes=p:install_write_tap(0xc008,0xc009,'pio-w',function(a,d,mask)if active and (mask&0xff00)~=0 then wave_writes=wave_writes+1 end end)
for name,index in pairs(m.devices[':'].items) do if name:match('/m_native_wave$') then wave=emu.item(index) end end
assert(wave)
local function wave_snapshot(name)
 local t={};for i=0,0x2fff do t[#t+1]=string.char(wave:read(i)) end
 local f=assert(io.open(name..'.bin','wb'));f:write(table.concat(t));f:close()
end
local function code_snapshot()
 local t={};for i=s.overlay_exec+2,s.overlay_exec+65 do t[#t+1]=string.char(p:read_u8(i)) end
 local f=assert(io.open('retrieved-code.bin','wb'));f:write(table.concat(t));f:close()
end
_G.overlay_tap=p:install_write_tap(s.overlay_stage,s.overlay_stage+1,'overlay-stage',function(a,d,mask)
 if d==1 then active=true;wave_snapshot('before-wave')
 elseif d==4 then wave_snapshot('written-wave')
 elseif d==5 then code_snapshot();m.debugger:command('trace overlay-execution.log,maincpu,noloop')
 elseif d==6 then m.debugger:command('trace off');wave_snapshot('before-restore')
 elseif d==7 then active=false;wave_snapshot('restored-wave') end
end)
local age=0;local pressed=false;local exported=false
emu.register_frame_done(function()
 local phase=p:read_u16(s.overlay_phase)
 if phase==1 then age=age+1;if age>=8 and not pressed then m.ioport.ports[':PANEL2']:field(1):set_value(1);pressed=true end
 elseif phase==2 then m.ioport.ports[':PANEL2']:field(1):set_value(0);age=0
 elseif phase==5 or phase==9 then age=age+1;m.ioport.ports[':PANEL2']:field(1):set_value(0);if age>5 and not exported then m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true end end
end)
function peripheral_finish()local gv={};for k,v in pairs(gate_values)do gv[#gv+1]=string.format('"%02X":%d',k,v)end;local wf=assert(io.open('word-context.json','w'));wf:write(string.format('{"transactions":%d,"selector_writes_inside":%d,"ras_high":%d,"gate_values":{%s},"gate_writes":[%s]}',word_transactions,selector_writes,ras_high,table.concat(gv,','),table.concat(gate_writes,',')));wf:close();local iq=assert(io.open('overlay-init.json','w'));iq:write('['..table.concat(init_words,',')..']');iq:close();local q=assert(io.open('overlay-bus.json','w'));q:write(string.format('{"early_crt_writes":%d,"wave_word_reads":%d,"wave_word_writes":%d}',early_crt,wave_reads,wave_writes));q:close();assert(exported,'overlay did not finish/export');local pixels=m.screens[':crt_screen']:pixels();local f=assert(io.open('complete.bgra','wb'));f:write(pixels);f:close()end
"""
 if sdk_wave:
  lua=lua.replace("(p:read_u16(s.overlay_stage)<7 or p:read_u16(s.overlay_stage)==10)","(p:read_u16(s.overlay_stage)>=1 and p:read_u16(s.overlay_stage)<=6)")
  lua='''local invalid_writes=0
_G.sdk_invalid=p:install_write_tap(0xc000,0xffff,'sdk-invalid',function(a,d,mask)if p:read_u16(s.wave_sdk_validating)==1 and p:read_u16(0x10e)==0x400 then invalid_writes=invalid_writes+1 end end)
'''+lua
  lua=lua.replace('function peripheral_finish()',"function peripheral_finish()assert(invalid_writes==0,'invalid API request touched hardware');")
 else:
  lua=lua.replace("p:read_u16(s.overlay_phase)==2 and", "p:read_u16(s.overlay_phase)==2 and p:read_u16(s.overlay_gate_before)~=0 and")
 observer=work/'observer.lua';observer.write_text(lua)
 o=run_fixture(image,manifest['symbols'],work/'native',arrays=arrays,observer_extension=observer,max_frames=3600,debugger_trace=True)
 assert_initialization(o,image,work/'native')
 assert o['overlay_phase']==([9] if mutation in ('log','corrupt-log','close') else [5]),{k:o[k] for k in arrays}
 expected={None:(0,4),'corrupt':(41,0),'result':(43,1),'log':(0,4),'corrupt-log':(41,0),'close':(0,4),'wave-write-timeout':(7,0),'skip-dummy':(40,0),'skip-init':(0,4),'selector-churn':(0,4),'skip-ras':(0,4)}[mutation]
 if sdk_wave and mutation=='skip-ras':expected=(47,4)
 assert (o['overlay_error'][0],o['overlay_calls'][0])==expected and o['overlay_restored']==([0] if mutation=='wave-write-timeout' else [1]),{k:o[k] for k in arrays}
 wanted=[((x^0x7601)+0x1234)&65535 for x in [0,0x1234,0xffff,0x7601]]
 assert o['overlay_results'][:expected[1]]==wanted[:expected[1]]
 native=work/'native';report=extract(native/'floppy-export.img');assert report['valid']
 assert len(report['attempts'])==1 and report['attempts'][0]['status']==('unfinished' if mutation in ('log','corrupt-log') else 'pass' if not expected[0] else 'fail')
 assert o['overlay_io_error']==([10] if mutation in ('log','corrupt-log','close') else [0])
 measurements=decode(report)
 assert o['overlay_failed_stage']==[6 if sdk_wave and mutation=='skip-ras' else {None:0,'corrupt':4,'result':5,'log':0,'corrupt-log':4,'close':0,'wave-write-timeout':2,'skip-dummy':3,'skip-init':0,'selector-churn':0,'skip-ras':0}[mutation]]
 a=image.read_bytes();b=(native/'floppy-export.img').read_bytes();assert a[:2053*512]==b[:2053*512] and a[2055*512:]==b[2055*512:]
 before=(native/'before-wave.bin').read_bytes();after=(native/'restored-wave.bin').read_bytes();assert before==after
 written=((native/'written-wave.bin') if (native/'written-wave.bin').exists() else (native/'before-restore.bin')).read_bytes() if mutation!='wave-write-timeout' else before
 assert written[:0x2000]==before[:0x2000] and written[0x2040:]==before[0x2040:]
 bus=json.loads((native/'overlay-bus.json').read_text());assert bus['early_crt_writes']==0,bus
 assert (bus['wave_word_reads'],bus['wave_word_writes'])==((128,0) if mutation=='wave-write-timeout' else (192,128) if mutation=='skip-dummy' else (384,128)),bus
 code=manifest['symbols']['overlay_exec']+2;trace=(native/'overlay-execution.log').read_text() if (native/'overlay-execution.log').exists() else ''
 entry_hits=len(re.findall(r'(?im)^\s*0*'+format(code,'X')+r':',trace))
 assert entry_hits==expected[1],('independent execution-entry count',hex(code),entry_hits,trace[:300])
 if mutation not in ('corrupt','corrupt-log','wave-write-timeout','skip-dummy'):assert (native/'retrieved-code.bin').read_bytes()==written[0x2000:0x2040]
 assert o['overlay_init_state_error']==[0]
 init=json.loads((native/'overlay-init.json').read_text());expected_init=init_sequence();init_match=init==expected_init
 assert init_match==(mutation!='skip-init'),(len(init),len(expected_init),init[:12])
 assert o['overlay_init_done']==([0] if mutation=='skip-init' else [4])
 word_context=json.loads((native/'word-context.json').read_text());assert word_context['transactions']==(64 if mutation=='wave-write-timeout' else 320),word_context
 assert word_context['selector_writes_inside']==(320 if mutation=='selector-churn' else 0),word_context
 assert word_context['ras_high']==(320 if mutation=='skip-ras' else 0),word_context
 gb=o['overlay_gate_before'][0];gd=o['overlay_gate_during'][0];ga=o['overlay_gate_after'][0]
 assert word_context['gate_writes']==([] if mutation=='skip-ras' else [gb&0xf7,gb]*((3 if mutation=='wave-write-timeout' else 5) if sdk_wave else 1)),word_context
 state_error=int(sdk_wave and mutation=='skip-ras')
 assert gb&8 and gd==(gb if mutation=='skip-ras' else gb&0xf7) and ga==gb and o['overlay_gate_state_error']==[state_error],(gb,gd,ga)
 for row in measurements:assert row['gate']==dict(before=gb,during=gd,after=ga,state_error=state_error,contract_met=mutation!='skip-ras')
 if sdk_wave:
  assert o['wave_sdk_rejected']==[20] and o['wave_sdk_state_error']==[0],o
  assert o['wave_sdk_calls']==([2,1] if mutation=='wave-write-timeout' else [3,2]),o
 result=dict(gate=dict(before=gb,during=gd,after=ga),word_context=word_context,init_writes=len(init),init_sequence_match=init_match,rejected_by_host=mutation in ('skip-init','selector-churn','skip-ras'),image_sha256=digest(image),rom_sha256=o['rom_sha256'],native_sha256=o['native_sha256'],mutation=mutation,io_error=o['overlay_io_error'][0],failed_stage=o['overlay_failed_stage'][0],error=expected[0],calls=expected[1],trace_entry_hits=entry_hits,execution_address=code,restored=bool(o['overlay_restored'][0]),bus=bus,adjacent_bytes_preserved=True,returned_values=o['overlay_results'],measurements=measurements,report=report)
 if sdk_wave:result['sdk']=dict(c_calls=o['wave_sdk_calls'][0],cpp_calls=o['wave_sdk_calls'][1],rejected=o['wave_sdk_rejected'][0],state_error=o['wave_sdk_state_error'][0])
 (work/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return image,manifest,result

if __name__=='__main__':
 import argparse
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--extract',required=True,type=Path);args=parser.parse_args()
 report=extract(args.extract);assert report['valid'],report
 print(json.dumps(dict(journal=report,measurements=decode(report)),indent=2))
