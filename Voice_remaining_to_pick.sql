-- Optimized query for Voice remaining items to pick
select pl.slot_id, 
       ss.section_desc,
       su.shipping_tag_id, 
       ru.rcv_unit_tag_id,
       su.ship_unit_qty/it.vnpk_qty as cases,
       ru.rcv_method_code,
       su.dest_store_nbr, 
       su.cur_loc_slot_id, 
       su.label_type_code, 
       ru.label_type_code, 
       ru.label_grid_id,
       su.create_ts, 
       su.divert_ts
from 
dc_sys_order_prcss:shipping_unit su
inner join dc_sys_receiving:receiving_unit ru on su.rcv_unit_id = ru.rcv_unit_id
inner join item it on ru.item_nbr = it.item_nbr
inner join prime_location pl on ru.item_nbr = pl.item_nbr
inner join slot sl on pl.slot_id = sl.slot_id
inner join dc_sel_section ss on sl.dc_sel_section_id = ss.dc_sel_section_id
where su.ship_unit_stat_cd = 1  --- ship_unit_stat_cd not in (1,4,5,19)
  and su.divert_ts is null
  and su.cur_loc_slot_id <> 'V0003'
  --and su.inbnd_ship_tag_id is null
  --and su.shipping_tag_id <> ru.rcv_unit_tag_id
  and ru.rcv_method_code not in (6, 21)
  and (ss.section_desc like '%Aerosol%' 
       or ss.section_desc like '%Region%' 
       or ss.section_desc like '%Kraft%'
       or ss.section_desc like '%Voice%')
  and ss.section_desc not like '%BP%'
  and ss.section_desc not like '%IPOD%'