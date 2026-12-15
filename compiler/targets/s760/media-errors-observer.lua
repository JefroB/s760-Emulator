local stage=0;local applied=0;local exported=false
_G.media_stage_tap=p:install_write_tap(s.media_stage,s.media_stage+1,'media-error-stage',function(a,d,mask)
 if d==1 or d==2 or d==3 or d==5 then stage=d end
end)
emu.register_frame_done(function()
 local port=m.ioport.ports[':NATIVE_MEDIA']
 if stage~=applied then
  for _,mask in ipairs({1,4,0x20}) do port:field(mask):set_value(0) end
  if stage==1 then port:field(0x20):set_value(1) elseif stage==2 then port:field(4):set_value(1) elseif stage==3 then port:field(1):set_value(1) end
  applied=stage
 end
 if stage==5 and not exported then port:field(2):set_value(1);port:field(0x80):set_value(1);exported=true end
end)
function peripheral_finish()end
