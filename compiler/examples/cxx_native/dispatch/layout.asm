; Independently authored Itanium ABI objects for call/layout interoperability.
; No type_info is supplied: these objects may only be used by the dispatch tests,
; never by typeid/dynamic_cast or lifetime tests. Compiler RTTI stays enabled.
.section .data.foreign_objects,kind=data,align=2
.global foreign_object,virtual_object
foreign_object: .word left_slots,11,right_slots,17,23
virtual_object: .word virtual_slots,29,31
left_header: .word 0,0
left_slots: .funcaddr _ZNK4Left5applyEj
right_header: .word -4,0
right_slots: .funcaddr _ZNK5Right5applyEj
; Virtual's vbase offset occupies the word at vptr-6.
virtual_header: .word 4,0,0
virtual_slots: .word 0
