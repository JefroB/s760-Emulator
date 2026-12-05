"""Bounded authored-profile duplex acceptance; no private mixer resources."""
import json
from pathlib import Path

from compiler import s760_audio_diagnostic as audio
from compiler.s760_failures_probe import application
from compiler.s760_duplex_guard_probe import execute


def build(work, runtime, *, scalar_lifecycle=True):
    def transform(source):
        source = application(source, include_dma=False)
        return source.replace('S760 AUD5 POSITION TEST', 'S760 AUTHORED AUDIO TEST').replace(
            'MIXER ROUTING UNVERIFIED', 'AUTHORED MIXER CANDIDATE')

    image, meta = audio.build(
        work, runtime, application_transform=transform,
        authored_profile=dict(bit7=[True]*192, control8=0x58bd, control10=0x9f,
                              note_policy='scalar-lifecycle' if scalar_lifecycle else 'minimal'))
    target = image.with_name('S760AUT3.IMG' if scalar_lifecycle else 'S760AUTM.IMG')
    image.rename(target)
    meta.update(image_name=target.name, summary_schema=4,
                groups=['authored mixer duplex, guards, restoration, raw PCM'],
                duplex_settle_us=3000000,
                physical_status='pending', scalar_lifecycle=scalar_lifecycle,
                pending=['authored program physical playback and capture qualification'])
    (Path(work)/'package.json').write_text(json.dumps(meta, indent=2)+'\n')
    return target, meta
