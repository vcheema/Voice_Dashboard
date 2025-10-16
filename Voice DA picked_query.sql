----DA Voice pick
select uo.userid, first_name, last_name, operation_ts, 
to_char(extend (operation_ts, hour to second),'%H') as hour_nbr,
rcv_unit_tag_id, 
put_unit_qty/whpk_qty pick_qty, ru.item_nbr, item1_desc, create_date from 
dc_sys_common:user_operation uo, 
dc_sys_common:user us, 
dc_sys_receiving:receiving_unit ru,
dc_sys_common:item it
where uo.userid=us.userid
and uo.rcv_unit_id=ru.rcv_unit_id
and label_grid_id=10
and ru.item_nbr=it.item_nbr
and activity_code=3
and operation_ts>=TODAY