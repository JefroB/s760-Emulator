# Physical CRT drawing and higher-mode evaluation — 2026-10-25

The S760CRT candidate draws working text, borders, colour bars, geometry and
fine-detail pages on the user's physical S-760 through S-video-to-HDMI. The
returned journal validates all four baseline transfer/readback checks and final
operator Pass answers, retaining the first geometry Retry. The user explicitly
confirmed that Select/Confirm dialogs appeared on both CRT and LCD and reported
that the colour bars looked good. Those two observations are not photographs.

IMG_0724 shows readable text, the enclosing border and checker/cross geometry.
IMG_0725 shows the baseline vertical/horizontal line and fine-grid layout.
IMG_0726 shows the full framed experimental higher-mode comparison: the finest
left-hand detail is strongly attenuated toward gray, while the coarser right
lines/grid remain distinct. This is consistent with filtering somewhere in the
video/converter/display/capture path; it does not isolate the cause. The image
supports bounded operation of the programmed640x200 candidate, not lossless
end-to-end640-dot visibility. Native rendering of this mode remains BUG-269.

The test94 payload is `01000000fc007e00`: experiment tried, no recorded draw or
restoration error, normal controlFC and experimental7E. Its automatic visual
result is absent; the Pass is the operator observation. Completing that path
requires restoration and baseline redraw before observation. No separate photo
of the restored baseline was supplied.

Returned image SHA256:
`caa0d06ca12d4f9b5ec229db8c4cc2fe937274b8da1ac6b903837cb25f55ba72`.
Exactly log sectors2053..2064 changed; all other bytes match the pristine image
SHA256 `d9aed65342324b64c19a898875a00662cce07e4866bf14266da7dda3bbdb7aec`.
The [durable record](../condensed/validation/s760-crt-physical-2026-10-25.json)
contains capture hashes, exact extraction and evidence limits. Originals remain
unchanged outside maintained documentation.

Tasks25.2.5 and25.2.6 are complete for this bounded evaluation; the native model,
colour metrology and finer end-to-end sharpness remain separate limits. The old
missing-drawing defect BUG-264 is resolved on this configuration by the complete
candidate, without claiming which individual change caused the repair. The user
reported very slow drawing; transfer optimization and a measured benchmark are
now required separately. Functional drawing success is not a frame-rate result.
