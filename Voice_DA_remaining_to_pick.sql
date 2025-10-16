----DA NonCon remaining

select rcv_unit_tag_id, item_nbr,item1_desc, rcv_qty,ship_qty, label_grid_id, 
 assigned_slot_id, actual_slot_id, dt_rcvd, assign_door_id door from 
 (select rcv_unit_tag_id, ru.item_nbr,item1_desc, orig_rcvd_unit_qty/whpk_qty rcv_qty,sum(ship_unit_qty/whpk_qty) ship_qty, label_grid_id, 
 assigned_slot_id, actual_slot_id, date(received_ts) dt_rcvd, receiver_nbr 
 from 
 dc_sys_receiving:receiving_unit ru,
 dc_sys_order_prcss:shipping_unit su, 
 dc_sys_common:item it
 where su.rcv_unit_id=ru.rcv_unit_id and parent_label_id is null and rcv_unit_stat_code=31 and label_grid_id=10 and induction_lbl_id=1
 and ship_unit_stat_cd=1 and ru.item_nbr=it.item_nbr
 group by rcv_unit_tag_id, ru.item_nbr,item1_desc, rcv_qty, label_grid_id, assigned_slot_id, actual_slot_id, dt_rcvd, receiver_nbr) rv
 left outer join dc_sys_receiving:dc_receiver as dr on rv.receiver_nbr=dr.receiver_nbr
 left outer join dc_sys_receiving:appointment as ap on dr.appointment_nbr=ap.appointment_nbr
 where rcv_qty-ship_qty=0