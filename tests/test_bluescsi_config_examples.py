"""Guard the shipped directory-mode INI contract; not physical acceptance."""
import configparser
from pathlib import Path, PurePosixPath


ROOT = Path(__file__).resolve().parents[1]


def test_image_collection_config_uses_leaf_names_and_explicit_directories():
    config = configparser.ConfigParser(interpolation=None)
    config.read(ROOT / 'patches/gb6-scsi/bluescsi.example.ini')
    for target, device_type, block_size in [(1, 2, 2048), (2, 0, 512),
                                           (3, 2, 2048), (6, 2, 2048)]:
        section = config[f'SCSI{target}']
        folder, leaf = section['ImgDir'], section['Img0']
        assert folder == f'CD{target}'
        assert '/' not in leaf and '\\' not in leaf and leaf not in ('', '.', '..')
        assert int(section['Type']) == device_type
        assert int(section['BlockSize']) == block_size
        # Release scsiDiskGetNextImageName prepends dirname even when Img0
        # begins with '/'. Reject that input rather than normalizing it away.
        wire_path = folder.rstrip('/') + '/' + leaf
        assert PurePosixPath(wire_path).parts == (folder, leaf)
