-- Optimized query for Voice processed/picked items
select uo.slot_id,
picked_unit_qty, 
operation_ts, 
section_desc
from 
user_operation uo,
slot sl,
dc_sel_section ss
where 
activity_code in (3, 8) 
and uo.slot_id=sl.slot_id
and sl.dc_sel_section_id=ss.dc_sel_section_id
and picked_unit_qty>0
and operation_ts>=TODAY
and section_desc not like ('%BP%')
and section_desc not like ('%IPOD%')