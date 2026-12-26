(function(root,factory){
 if(typeof module==='object'&&module.exports)module.exports=factory();
 else root.LabDeviceChoices=factory();
})(typeof globalThis!=='undefined'?globalThis:this,function(){
 function choices(devices,station){
  const returning=station.action==='RETURN';
  const studentId=station.student&&station.student.id;
  const visible=returning?devices.filter(d=>studentId!=null&&d.status==='BORROWED'&&d.student_id===studentId):devices;
  return visible.map(device=>{
   const unavailable=!returning&&(device.status!=='AVAILABLE'||Boolean(device.maintenance));
   const reason=!returning?(device.maintenance||device.status==='MAINTENANCE'?'Đang bảo trì':device.status==='BORROWED'?'Đang được mượn':''):'';
   return {device,disabled:station.phase!=='WAIT_DEVICE'||unavailable,label:reason||(returning?'Trả':'Chọn')};
  });
 }
 return {choices};
});
