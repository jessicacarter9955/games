-- Editable semantic design tokens. No engine-specific binary texture patching.
local M={}
M.palette={sky="#73CEF7",stripe="#61BBF2",header="#1B384A",header_alt="#203F52",panel="#427DA5",row="#79C2F9",row_locked="#183445",row_line="#4D96CF",button="#153749",white="#F7FBFF",green="#1CE33C",red="#E95B62",muted="#9CBBD0",yellow="#FFE600",modal="#184359",black="#091C29"}
M.skins={"candy","candy_mint","candy_gold"}
M.buttons={{"settings","Settings"},{"stats","Stats"},{"skins","Skins"},{"bonus","Bonus"}}
function M.color(key)
 local s=M.palette[key] or key
 return vmath.vector4(tonumber(s:sub(2,3),16)/255,tonumber(s:sub(4,5),16)/255,tonumber(s:sub(6,7),16)/255,1)
end
return M
