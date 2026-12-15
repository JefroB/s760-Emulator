"""Task25 extended integrated panel/media/RAM candidate and independent decoder."""
import struct
import zlib
import json
from pathlib import Path

TESTS=list(range(150,160))

def pattern(seed,n=512):
    return bytes((i*37+(i>>8)*19+seed)&255 for i in range(n))

def decode_records(records):
    cases=[]
    for r in records:
        test=r['test']
        if test not in TESTS or r['phase']!=2:continue
        data=bytes.fromhex(r['payload_hex'])
        version=int.from_bytes(data[:2],'little')
        length={150:80,151:160,152:184}.get(test,232 if version==2 else 208)
        if len(data)!=length:raise ValueError('systems payload length')
        w=list(struct.unpack('<'+'H'*(len(data)//2),data))
        if w[0] not in ((1,2) if test>=153 else (1,)):raise ValueError('systems payload version')
        passed=False
        if test==150:
            expected=[1,2,4,8,16,0x101,0x102,0x104,0x201,0x202,0x204,0x301,0x302,0x304]
            passed=w[1]==1 and w[2]==0 and w[4]==16 and w[8:22]==expected and all(3<=x<=32767 for x in w[22:24])
        elif test==151:
            crcs=[zlib.crc32(pattern(lba+113)) for lba in range(2848,2880)]
            actual=[w[i]|w[i+1]<<16 for i in range(16,80,2)]
            passed=w[1:8]==[5,0,0,32,2879,64,64] and actual==crcs
        elif test==152:
            passed=(w[1:6]==[5,0,0,26,26] and w[7:9]==[26,26]
                    and w[12:38]==[(0x51a7^(i*0x1021))&65535 for i in range(26)] and w[40:66]==w[66:92])
        else:
            if w[4]!=test-153:raise ValueError('SCSI target identity mismatch')
            if w[5]==11:
                passed=test!=158 and w[1:3]==[1,0] and not any(w[6:104])
            elif w[5]==0:
                inquiry=data[32:68];last,size=struct.unpack('>II',data[68:76])
                if (w[8]|w[9]<<16)!=last or (w[10]|w[11]<<16)!=size or w[6]!=inquiry[0]&31:
                    raise ValueError('SCSI capacity/inquiry evidence differs')
                passed=w[1:4]==[5,0,0] and w[7]==1 and size in (512,2048) and w[6] in (0,5)
                if test==158:
                    passed=passed and size==512 and w[6]==0 and last>=64 and w[38:40]==[4,4]
                    for i in range(4):
                        j=72+i*8
                        passed=passed and w[j:j+2]==w[j+6:j+8] and w[j+4:j+6]==[0,0]
                        passed=passed and (w[j+2]|w[j+3]<<16)==zlib.crc32(pattern(29+i*53))
        if r['automatic'] not in (1,2,3):raise ValueError('systems automatic verdict invalid')
        if r['automatic']!=3 and (r['automatic']==1)!=bool(passed):raise ValueError('systems raw evidence contradicts verdict')
        cases.append(dict(test=test,run=r['run'],attempt=r['attempt'],passed=bool(passed) and r['automatic']==1,words=w))
    return cases

def check_bus(path,fixtures,report,*,skip_write=False):
    """Check the read-only SPC handshake trace against independently generated media bytes.
    Replay every READ/WRITE; check all original device bytes after restoration.
    No target memory is written by the observer.
    """
    bus=json.loads(Path(path).read_text())
    models={target:bytearray(Path(fixtures[name]).read_bytes()) for target,name in
            [(0,'HD0.img'),(1,'CD1.iso'),(5,'HD50_512.img')] if name in fixtures}
    originals={k:bytes(v) for k,v in models.items()};writes=[];reads=[]
    for t in bus['scsi']:
        select,*cdb=t['packet'];data=bytes.fromhex(t['data'])
        targets=[i for i in range(7) if select==0x80|(1<<i)]
        assert len(targets)==1,'SCSI selection has multiple targets'
        target=targets[0];assert target in models,'unexpected SCSI target responded'
        assert cdb[0] in (0x12,0x25,0x28,0x2a),'unapproved SCSI command'
        if cdb[0]==0x12:
            assert len(cdb)==6 and cdb[1:]==[0,0,0,36,0] and len(data)==36
            assert data[0]&31==(5 if target==1 else 0)
        elif cdb[0]==0x25:
            assert len(cdb)==10 and not any(cdb[1:])
            assert data==struct.pack('>II',len(models[target])//(2048 if target==1 else 512)-1,2048 if target==1 else 512)
        else:
            assert len(cdb)==10 and cdb[1]==0 and cdb[6:]==[0,0,1,0]
            lba=int.from_bytes(bytes(cdb[2:6]),'big');size=2048 if target==1 else 512
            assert len(data)==size and (lba+1)*size<=len(models[target])
            if cdb[0]==0x28:
                assert data==models[target][lba*size:(lba+1)*size],'SCSI read differs from actual fixture'
                reads.append((target,lba))
            else:
                assert target==5 and lba in (8,31,32,127) and not skip_write,'write escaped authorized scratch target'
                models[target][lba*size:(lba+1)*size]=data;writes.append((target,lba))
    assert writes==([] if skip_write else [(5,lba) for lba in (8,31,32,127) for _ in range(2)])
    assert all(bytes(v)==originals[k] for k,v in models.items()),'SCSI restoration differs'
    assert len(reads)==(4 if 5 not in models else 6)+(0 if skip_write else 12)
    assert len(bus['wave'])==2 and bus['wave'][0]==bus['wave'][1],'wave restoration differs'
    wave=next(c for c in report['systems'] if c['test']==152)
    assert wave['words'][40:66]==bus['wave'][0] and wave['words'][66:92]==bus['wave'][1]
    for case in report['systems']:
        if case['test']<153 or case['test']-153 not in originals:continue
        target=case['test']-153;w=case['words'];size=2048 if target==1 else 512
        assert w[12]|w[13]<<16==zlib.crc32(originals[target][:size])
        assert struct.pack('<32H',*w[40:72])==originals[target][:64]
    return dict(scsi_writes=len(writes),scsi_reads=len(reads),wave_restored=True)
