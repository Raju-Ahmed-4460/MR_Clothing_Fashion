/* AUVRIVA — manager operations, order workflows, returns and reports */
function managerDashboard(){
  if(role!=='manager')return '';
  const common=staffCommon();if(common!==undefined)return common;
if(page==='Returns')return head('Returns','Inspect returned items and forward refund approvals.')+panel('Return queue',returnTable());
if(page==='Daily reports')return staffReport();
if(page==='Support')return supportPage();
return staffRecordPage();
}
