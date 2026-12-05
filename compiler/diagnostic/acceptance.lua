-- External media insertion/export only. Journal bytes come from guest FDC I/O.
local stage=0
_G.diag_stage_tap=p:install_write_tap(s.diag_stage,s.diag_stage+1,'diag-stage',function(a,d,mask)
 stage=d
 if stage==1 then m.ioport.ports[':NATIVE_MEDIA']:field(1):set_value(1) end
end)
local exported=false
emu.register_frame_done(function()
 if stage==2 and not exported then
  m.ioport.ports[':NATIVE_MEDIA']:field(2):set_value(1);exported=true
 end
end)
function peripheral_finish() assert(exported,'diagnostic did not finish') end
