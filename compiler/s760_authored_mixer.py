"""Standalone authored mixer candidate; explicit policy, not SDK-qualified."""
from compiler.s760_mixer_program import (
    Instruction,Operand,Addend,gain_event_requirements,serial_input_requirements,
    merge_requirements,place_bus_transfers_with_shelves,shelving_requirements,
    snapshot_clear_requirements,place_dc_with_live_voices)
from compiler.s760_mixer_program_image import assemble
from compiler.s760_mixer_control_policy import bind


def generate(*,bit7,routing="identity",voice_order=None):
    if routing not in ("identity","main"):raise ValueError("unsupported routing")
    bus=lambda i: 0 if routing=="main" else 2*(i%4)
    order=tuple(range(24)) if voice_order is None else tuple(voice_order)
    if len(order)!=24 or any(type(v) is not int for v in order) or set(order)!=set(range(24)):
        raise ValueError('voice order must be an explicit24-channel permutation')
    """Identity routing, neutral EQ, muted voices, no analog input monitoring.

    Returns the upload image AND relocated parameter metadata. Consumers must
    not apply the private original-OS note or mixer-slot tables to this image.
    """
    starts=[4,11,19,27,34,42,50,59,69,77,84,92]
    starts += [s+96 for s in starts]
    windows=[(s,(starts[(i+1)%24]-s)%192,bus(order[i]),bus(order[i])+1,0,0)
             for i,s in enumerate(starts)]
    sources=(*range(8,16),95,97)
    neutral=(0x1400,0,0)
    sections=[(source,(98+3*i,99+3*i,100+3*i),neutral,neutral)
              for i,source in enumerate(sources)]
    deadlines=(190,95,191,96,31,128,32,129,33,97)
    reserved=merge_requirements(
        gain_event_requirements([(t,100+3*i,0x1400) for i,t in enumerate(deadlines)]),
        serial_input_requirements(31,90,1,controls=0x90),
        serial_input_requirements(127,91,1,controls=0x90))
    demands,eq_starts,issues,snapshots=place_bus_transfers_with_shelves(
        sections,windows,reserved,[(b,b+8) for b in range(8)],voice_search_limit=3000)
    reserved=merge_requirements(reserved,
        *(shelving_requirements(t,*section) for t,section in zip(eq_starts,sections)),
        *(snapshot_clear_requirements(t,b,b+8) for t,b in snapshots))
    demands,dc_starts,issues=place_dc_with_live_voices(
        [(90,94,95),(91,96,97)],windows,reserved,snapshots=snapshots,
        voice_search_limit=3000)
    bound,controls=bind(demands,bit7=bit7,serial_inputs={31:1,127:1})
    idle=Instruction(Operand.RAM,Addend.ZERO,0x80)
    image=assemble(bound,controls=controls,idle=idle,idle_coefficient=0,tail=[(idle,0)]*8)
    voices=[dict(channel=order[i],issue=t,left_gain=(t+1)%192,right_gain=(t+2)%192,
                 left_bus=bus(order[i]),right_bus=bus(order[i])+1,
                 left_read=(t+1)%192,right_read=(t+2)%192,
                 left_write=(t+3)%192,right_write=(t+4)%192)
            for i,t in enumerate(issues)]
    voices.sort(key=lambda v:v['channel'])
    eq=[dict(section=i,start=t,high=[(t+j)%192 for j in (5,3,1)],
             low=[(t+j)%192 for j in (7,2,4)],states=list(sections[i][1]))
        for i,t in enumerate(eq_starts)]
    metadata=dict(schema=1,profile='authored-identity-experimental',voices=voices,eq=eq,
                  output_gain=[(t-2)%192 for t in deadlines],dc_starts=list(dc_starts),
                  snapshots=list(snapshots),active_slots=192,upload_slots=200,
                  routing=routing,analog_monitor=False,hardware_qualified=False,
                  voice_order=list(order),input_order_qualified=False,
                  input_order_policy='synthetic-identity' if voice_order is None else 'explicit-candidate',
                  original_note_tables_compatible=False)
    return image,metadata
