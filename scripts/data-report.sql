\pset border 1
\echo ===== TOTALS (live projects) =====
select
 (select count(*) from projects where deleted_at is null) as projects,
 (select count(*) from images i join projects p on p.id=i.project_id where p.deleted_at is null) as photos,
 (select pg_size_pretty(coalesce(sum(i.size_bytes),0)) from images i join projects p on p.id=i.project_id where p.deleted_at is null) as photo_size,
 (select count(*) from findings f join projects p on p.id=f.project_id where p.deleted_at is null) as findings,
 (select count(*) from inspections n join projects p on p.id=n.project_id where p.deleted_at is null) as inspections;
\echo
\echo ===== FINDINGS BY REVIEW STATUS =====
select f.review_status, count(*) from findings f join projects p on p.id=f.project_id where p.deleted_at is null group by 1 order by 2 desc;
\echo
\echo ===== INSPECTIONS BY STATUS =====
select n.status, count(*) from inspections n join projects p on p.id=n.project_id where p.deleted_at is null group by 1 order by 2 desc;
\echo
\echo ===== PHOTO ANALYSIS BY STATUS =====
select j.status, count(*) from analysis_jobs j join images i on i.id=j.image_id join projects p on p.id=i.project_id where p.deleted_at is null group by 1 order by 2 desc;
\echo
\echo ===== PER PROJECT =====
select coalesce(p.partner_reference,'-') as ref, left(p.name,38) as project,
 (select count(*) from images i where i.project_id=p.id) as photos,
 (select count(*) from findings f where f.project_id=p.id) as findings,
 (select count(*) from inspections n where n.project_id=p.id) as inspections,
 (select pg_size_pretty(coalesce(sum(i.size_bytes),0)) from images i where i.project_id=p.id) as photo_size
from projects p where p.deleted_at is null order by 1;
\echo
\echo ===== LAST 14 DAYS (by day, LA time) =====
with live as (select id from projects where deleted_at is null),
ph as (select to_char(i.created_at at time zone 'America/Los_Angeles','YYYY-MM-DD') as day, count(*) as photos
       from images i where i.project_id in (select id from live) group by 1),
fi as (select to_char(f.created_at at time zone 'America/Los_Angeles','YYYY-MM-DD') as day, count(*) as findings
       from findings f where f.project_id in (select id from live) group by 1)
select ph.day, ph.photos, coalesce(fi.findings,0) as findings
from ph left join fi on fi.day=ph.day order by ph.day desc limit 14;
