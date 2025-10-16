-----voice order drop
select  
section_desc, 
freight_type, 
sum(prealloc) pre_alloc
from
(select *, 
case 
	when section_desc like ('%BP%')
	or section_desc like ('%IPOD%')
	then 
	'Breakpack'
	when section_desc like ('%Module%') 
	or section_desc like ('%OFF%') 
	or section_desc like ('%Jit%')
	then 
	'Casepack'
	when section_desc like ('%Region%') 
	or section_desc like ('%Kraft%')
	or section_desc like ('%Aerosol%')
	then 
	'Voice'
	when section_desc like ('%ASAP%')
	then
	'Breakpack'
	when section_desc like ('%Full P%')
	then
	'Full Pulls'
end as freight_type from
(select alloc_order_nbr,whs_order_nbr,
od.cyc_wave, rel_nbr, whse_area_code,
whs_order_line_nbr, item_nbr,
order_status_code, eff_release_date,
al_ovd_qty,
prealloc,
order_date, order_store_nbr,
create_ts, dc_sel_section_id, section_desc from
(select al.alloc_order_nbr,wo.whs_order_nbr,
cycle_nbr||wave_nbr cyc_wave, rel_nbr, ao.whse_area_code,
wl.whs_order_line_nbr, wl.item_nbr,
al.order_status_code, ao.eff_release_date,
floor(override_unit_qty/vnpk_qty) al_ovd_qty,
floor(al.pre_alloc_qty/vnpk_qty) prealloc,
order_date, order_store_nbr,
wo.create_ts
from 
dc_sys_order_prcss:warehouse_order wo,
dc_sys_order_prcss:whs_order_line wl,
dc_sys_order_prcss:alloc_order_line al,
dc_sys_order_prcss:alloc_order ao,
dc_sys_common:item it
where order_date=TODAY
and wo.whs_order_nbr=wl.whs_order_nbr
and wl.item_nbr=it.item_nbr
and al.whs_order_nbr=wl.whs_order_nbr
and al.whs_order_line_nbr=wl.whs_order_line_nbr
and al.alloc_order_nbr=ao.alloc_order_nbr
and ao.whse_area_code<>-1
and al.order_status_code<>'VO') od
left outer join 
(select * from 
(select *, ROW_NUMBER() OVER(PARTITION BY cyc_wave
       ORDER BY dc_sel_section_id ASC) AS rnbr from 
(select distinct cycle_nbr||wave_nbr cyc_wave, os.dc_sel_section_id,
section_desc
from 
dc_sys_common:store_op_schedule os,
dc_sys_common:dc_sel_section ss
where 
os.dc_sel_section_id=ss.dc_sel_section_id
and gregorian_date between TODAY-7 and TODAY))
where rnbr=1) as ws on od.cyc_wave=ws.cyc_wave))
where freight_type like 'Voice%'
group by 1, 2