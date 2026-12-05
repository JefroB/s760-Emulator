"""Run real browser input with synthetic peripheral REQ delays; no guest writes.

CLI: python tests/bluescsi_latency_probe.py OUTPUT OS DELAY LABELS_JSON [mount]
This test fixture is not a model of physical BlueSCSI SD timing.
"""
import sys, os, json, time, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import s760_runtime as sr
from PIL import Image
state=Path(sys.argv[1]).resolve()
disk=Path(sys.argv[2]).resolve()
delay=float(sys.argv[3])
state.mkdir(parents=True,exist_ok=False)
images=state/'images/CD1';images.mkdir(parents=True)
for i in range(50):(images/f'{i:03}.iso').write_bytes(bytes(2048))
mount=len(sys.argv)>5 and sys.argv[5]=='mount'
badapi=len(sys.argv)>5 and sys.argv[5]=='badapi'
badsig=len(sys.argv)>5 and sys.argv[5] in ('badsig','keyboard-error')
keyboard_error=len(sys.argv)>5 and sys.argv[5]=='keyboard-error'
colours=len(sys.argv)>5 and sys.argv[5]=='colours'
keyboard=len(sys.argv)>5 and sys.argv[5]=='keyboard'
keyboard_off=len(sys.argv)>5 and sys.argv[5]=='keyboard-off'
keyboard_right=len(sys.argv)>5 and sys.argv[5]=='keyboard-right'
grid=len(sys.argv)>5 and sys.argv[5]=='grid'
grid_list=len(sys.argv)>5 and sys.argv[5]=='grid-list'
if mount:
    (images/'000.iso').unlink()
    os.link(ROOT/'roms/SCSI/CD1/JMD_S760_Freeware_CD.iso', images/'000.iso')
scsi=state/'roms/SCSI';scsi.mkdir(parents=True)
(scsi/'CD1.iso').write_bytes(bytes(8192))
label_path=Path(sys.argv[4])
labels=json.loads(label_path.read_text())['labels']
# Peripheral fault injection only: hide target REQ from PSNS reads for a
# controlled interval. No guest RAM/register/PC writes or synthetic UI entry.
lua=(ROOT/'scripts/s760_runtime.lua').read_text()+f'''
local p=machine.devices[':maincpu'].spaces['program']
local events={{}}
local errors={{}}
local handoffs={{}}
local paints={{}}
local paintseen={{}}
local badapi={'true' if badapi or badsig else 'false'}
local badindex={36 if badsig else 49}
local altered=false
local start=nil
local delayed=false
local armed=true
local opcode=0
local function save()
 local f=assert(io.open('probe.json','w'));f:write(json.stringify({{events=events,errors=errors,handoffs=handoffs,paints=paints}}));f:close()
end
local wt=p:install_write_tap(0xe404,0xe405,'delay-selection',function(a,d,m)
 if (d&255)==0x24 then start=nil;delayed=false;armed=true end
end)
local rt=p:install_read_tap(0xe40a,0xe40b,'delay-req',function(a,d,m)
 local pc=machine.devices[':maincpu'].state['PC'].value
 if p:read_u16(0x10a)~=15 or pc<{labels['req']} or pc>={labels['ack']} then return end
 local op=p:read_u8(0x6008)
 if op~=0xda and op~=0xd7 and op~=0xd8 then return end
 if machine.devices[':maincpu'].spaces['register']:read_u16(0x2a)~=0 then return end
 if armed and (d&0x80)~=0 then
  start=machine.time:as_double();armed=false;opcode=op
  events[#events+1]={{opcode=op,start=start}};save()
 end
 if start and machine.time:as_double()-start<{delay} then return d&0xff7f end
 if start and not delayed then
  delayed=true;events[#events].finished=machine.time:as_double();save()
 end
end)
local et=p:install_write_tap(0x5fec,0x5fed,'browser-error-observer',function(a,d,m)
 if p:read_u16(0x10a)==15 then errors[#errors+1]={{value=d&m,seconds=machine.time:as_double()}};save() end
end)
local ht=p:install_write_tap(0x6014,0x6015,'mount-handoff-observer',function(a,d,m)
 if p:read_u16(0x10a)==15 and (d&m)==0x7601 then handoffs[#handoffs+1]=machine.time:as_double();save() end
end)
local bt=p:install_read_tap(0xe416,0xe417,'bad-api-once',function(a,d,m)
 if badapi and not altered and p:read_u16(0x10a)==15 and p:read_u8(0x6008)==0x12
  and machine.devices[':maincpu'].spaces['register']:read_u16(0x30)==badindex then
  altered=true;return d~1
 end
end)
local pt=p:install_write_tap(0xe808,0xe809,'keyboard-paint-observer',function(a,d,m)
 if machine.time:as_double()>35 and #paints<100 then
  local pc=machine.devices[':maincpu'].state['PC'].value
  local page=p:read_u16(pc<0x8000 and 0x102 or 0x104)
  local key=tostring(pc)..':'..tostring(page)
  if not paintseen[key] then
   paintseen[key]=true
   local sp=machine.devices[':maincpu'].spaces['register']:read_u16(0x18)
   local stack={{}};for j=0,7 do stack[#stack+1]=p:read_u16(sp+j*2) end
   paints[#paints+1]={{pc=pc,page=page,command=d&m,stack=stack}};save()
  end
 end
end)
_G.timeout_probe_taps={{wt,rt,et,ht,bt,pt}}
emu.register_frame_done(function()
 if p:read_u16(0x10a)==15 then
  local f=assert(io.open('browser.json','w'))
  local names={{}};for i=0,6 do local s='';for j=0,31 do local b=p:read_u8(0x5bf0+i*32+j);if b==0 then break end;s=s..string.char((b>=32 and b<=126) and b or 63) end;names[#names+1]=s end
  local message='';for j=0,17 do local b=p:read_u8(0x5cd0+723+j);if b==0 then break end;message=message..string.char(b) end
  f:write(json.stringify({{bank=p:read_u16(0x10a),mode=p:read_u16(0x5fe0),count=p:read_u16(0x5fe4),error=p:read_u16(0x5fec),names=names,message=message}}));f:close()
 end
end)
'''
script=state/'runtime.lua';script.write_text(lua)
original_popen=subprocess.Popen
def popen(command,**kwargs):
    command=list(command);command[command.index('-autoboot_script')+1]=str(script)
    kwargs['env']['S760_TOOLBOX_IMAGE_ROOT']=str(state/'images')
    return original_popen(command,**kwargs)
sr.subprocess.Popen=popen
probe_boot=Path(os.environ.get('S760_PROBE_BOOT',ROOT/'roms/BOOT/Roland_S-760_v1.11.BIN'))
nvram_source=os.environ.get('S760_PROBE_GB6_NVRAM')
if nvram_source:
    import shutil
    nvram=state/'nvram/s760';nvram.mkdir(parents=True)
    shutil.copyfile(nvram_source,nvram/'serial_eeprom')
cfg=sr.RuntimeConfig(ROOT/'mame-source/mames760.exe',probe_boot,disk,state,sound=False,throttle=False,pointing_device='auto')
with sr.NativeRuntime(cfg) as rt:
    def wait(seconds):
        target=rt.request('frames')[0]['seconds']+seconds
        deadline=time.monotonic()+50
        while rt.request('frames')[0]['seconds']<target:
            assert time.monotonic()<deadline
            time.sleep(.01)
    def capture(name):
        _,frames=rt.request('frames');Image.frombytes('RGBA',(640,480),frames[0][6:]).save(state/(name+'.png'))
    def click(x,y,right=False):
        rt.request('pointer',x=x,y=y);wait(.2)
        button='Mouse Right' if right else 'Mouse Left'
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name=button,down=True);wait(.1)
        if (keyboard or keyboard_error or keyboard_right or keyboard_off) and x==90:
            capture('pressed')
        rt.request('button',port=':NATIVE_MOUSE_BUTTONS',name=button,down=False);wait(.3)
    wait(22);capture('boot')
    if keyboard_off:
        click(10,98);wait(.5);capture('keyboard-disabled')
    click(120,5);wait(.5);capture('collections')
    if grid or grid_list:
        if grid_list:
            click(80,22);wait(10);capture('after')
        observations=[]
        for y in ((88,89,90,91,92,93,94) if grid_list else (74,76,78,80,82,84,86,88,90,92)):
            for x in ((135,145,155) if grid_list else (30,60,90,120)):
                click(x,y);wait(.2)
                _,frames=rt.request('frames')
                image=Image.frombytes('RGBA',(640,480),frames[0][6:])
                pink=sum(r>200 and g<100 and b>200 for r,g,b,_ in image.crop((0,280,640,400)).getdata())
                observations.append(dict(x=x,y=y,pink=pink))
                if pink:
                    image.save(state/'pink.png');break
            if pink:break
        (state/'grid.json').write_text(json.dumps(observations))
        capture('grid-end')
        click(25,78 if grid_list else 22);wait(10);capture('next-command')
        print(json.dumps(observations))
    else:
        click(80,22);wait(10);capture('after')
    if mount:
        click(80,22);wait(10);capture('mounted')
    if (badapi or badsig) and not keyboard_error:
        # The frame observer truncates/replaces its JSON while MAME is running.
        # Capture valid complete bytes before sending the explicit retry input.
        from observer_snapshot import capture_json
        capture_json(state/'browser.json',state/'first-error.json')
        click(80,22);wait(10);capture('retry')
    if colours:
        rt.request('pointer',x=5,y=100);wait(.5);capture('selected')
        rt.request('pointer',x=25,y=30);wait(.5);capture('hover')
        rt.request('pointer',x=5,y=100);wait(.5);capture('restored')
    if keyboard or keyboard_off or keyboard_right:
        click(int(sys.argv[6]) if len(sys.argv)>6 else 90,
              int(sys.argv[7]) if len(sys.argv)>7 else 82,right=keyboard_right)
        wait(1);capture('keyboard')
        click(25,78);wait(5);capture('next-command')
    if keyboard_error:
        click(90,82);wait(1);capture('keyboard')
        click(25,22);wait(10);capture('next-command')
    print((state/'probe.json').read_text())








