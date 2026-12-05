"""Build a review-only ImgDir picker extension; never flash or edit input files.

Composes the existing pinned filename/error fixes. Capability bit 0x08 is a
private candidate, not an upstream allocation. Requires explicit global opt-in.
"""
from pathlib import Path
import argparse
import difflib
import hashlib
import json
from patch_bluescsi_filenames import REVISIONS, patch_toolbox, patch_disk, replace_once

HELPER = r'''
// Private collection extension: all picker operations share this resolver.
static bool toolboxConfiguredCollections()
{
    return ini_getbool("SCSI", "ToolBoxUseImgDir", 0, CONFIGFILE) != 0;
}
static bool toolboxImageDirectory(int target, char *dir, size_t size)
{
    if (toolboxConfiguredCollections())
    {
        char section[16];
        snprintf(section, sizeof(section), "SCSI%d", target);
        // Disk configuration reads ImgDir into 32 bytes. Reject instead of
        // selecting a directory different from startup/cycling after truncation.
        int length = ini_gets(section, "ImgDir", "", dir, size, CONFIGFILE);
        if (length >= 31)
        {
            scsiDev.dataLen = 0;
            scsiDev.status = CHECK_CONDITION;
            scsiDev.target->sense.code = ILLEGAL_REQUEST;
            scsiDev.target->sense.asc = INVALID_FIELD_IN_CDB;
            scsiDev.phase = STATUS;
            return false;
        }
        if (length > 0) return true;
    }
    snprintf(dir, size, CD_IMG_DIR, scsiEncodeID(target));
    return true;
}
'''


def patch_collections(source):
    source = replace_once(source, 'static void onGetCapabilities()', HELPER + '\nstatic void onGetCapabilities()')
    source = replace_once(source, '    // bytes 2-7 reserved',
                          '''    // Private versioned identity; a reserved capability bit alone is ambiguous.
    if (toolboxConfiguredCollections())
    {
        scsiDev.data[1] |= 0x08;
        memcpy(scsiDev.data + 2, "S7CD", 4);
        scsiDev.data[6] = 1; // contract version
        scsiDev.data[7] = 0; // revision
    }
    // bytes 2-7 remain zero when the private extension is disabled''')
    declaration = '        char img_dir[4]; // "CDF" + NUL'
    lookup = '        snprintf(img_dir, sizeof(img_dir), CD_IMG_DIR, scsiEncodeID(img.getTargetId()));'
    if source.count(declaration) != 3 or source.count(lookup) != 3:
        raise ValueError('Unreviewed picker dispatch')
    return source.replace(declaration, '        char img_dir[MAX_FILE_PATH];').replace(
        lookup, '        if (!toolboxImageDirectory(img.getTargetId(), img_dir, sizeof(img_dir))) return 1;')


def prepare(source, destination):
    source, destination = Path(source), Path(destination)
    before = {n: (source/'src'/n).read_bytes() for n in next(iter(REVISIONS.values()))}
    hashes = {n: hashlib.sha256(b).hexdigest() for n,b in before.items()}
    revision = next((r for r,h in REVISIONS.items() if h == hashes), None)
    if not revision:
        raise ValueError('Unreviewed source hashes')
    after = {'BlueSCSI_Toolbox.cpp': patch_collections(patch_toolbox(before['BlueSCSI_Toolbox.cpp'].decode())),
             'BlueSCSI_disk.cpp': patch_disk(before['BlueSCSI_disk.cpp'].decode())}
    destination.mkdir(parents=True, exist_ok=False)
    (destination/'src').mkdir()
    for n,s in after.items(): (destination/'src'/n).write_bytes(s.encode())
    diff = ''.join(''.join(difflib.unified_diff(before[n].decode().splitlines(True), s.splitlines(True),
                    fromfile='a/src/'+n, tofile='b/src/'+n)) for n,s in after.items())
    (destination/'collections.patch').write_bytes(diff.encode())
    report = {'revision':revision, 'input_sha256':hashes,
              'output_sha256':{n:hashlib.sha256(s.encode()).hexdigest() for n,s in after.items()},
              'status':'source candidate only; private capability 0x08; no board build or hardware qualification'}
    (destination/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('source'); p.add_argument('destination')
    a=p.parse_args()
    print(json.dumps(prepare(a.source,a.destination),indent=2))
