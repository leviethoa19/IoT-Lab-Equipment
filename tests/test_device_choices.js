const test=require('node:test');
const assert=require('node:assert/strict');
const {choices}=require('../frontend/device_choices.js');
const devices=[
 {id:1,status:'AVAILABLE',maintenance:0,student_id:null},
 {id:2,status:'MAINTENANCE',maintenance:1,student_id:null},
 {id:3,status:'BORROWED',maintenance:0,student_id:1},
 {id:4,status:'BORROWED',maintenance:0,student_id:2}
];
test('borrow keeps maintenance visible but disables selection',()=>{
 const result=choices(devices,{action:'BORROW',phase:'WAIT_DEVICE',student:{id:1}});
 assert.equal(result.length,4);assert.equal(result[0].disabled,false);assert.equal(result[1].disabled,true);assert.equal(result[1].label,'Đang bảo trì');assert.equal(result[2].disabled,true);
});
test('borrow requires completion of student and face steps',()=>{
 for(const phase of ['WAIT_STUDENT','VERIFY_FACE','WAIT_SERVER','RESULT'])assert.ok(choices(devices,{action:'BORROW',phase}).every(x=>x.disabled));
});
test('return only shows active loans belonging to scanned student',()=>{
 const result=choices(devices,{action:'RETURN',phase:'WAIT_DEVICE',student:{id:1}});
 assert.deepEqual(result.map(x=>x.device.id),[3]);assert.equal(result[0].disabled,false);assert.equal(result[0].label,'Trả');
});
test('return is empty until a student is scanned',()=>assert.deepEqual(choices(devices,{action:'RETURN',phase:'WAIT_STUDENT'}),[]));
test('return is empty when that student has no open loan',()=>assert.deepEqual(choices(devices,{action:'RETURN',phase:'WAIT_DEVICE',student:{id:3}}),[]));
test('switching students changes the return list',()=>assert.deepEqual(choices(devices,{action:'RETURN',phase:'WAIT_DEVICE',student:{id:2}}).map(x=>x.device.id),[4]));
test('returned equipment disappears from return options',()=>{
 const updated=devices.map(d=>d.id===3?{...d,status:'AVAILABLE',student_id:null}:d);
 assert.deepEqual(choices(updated,{action:'RETURN',phase:'RESULT',student:{id:1}}),[]);
});
test('maintenance changed after previous refresh disables available device',()=>{
 const changed=devices.map(d=>d.id===1?{...d,maintenance:1,status:'MAINTENANCE'}:d);
 assert.equal(choices(changed,{action:'BORROW',phase:'WAIT_DEVICE',student:{id:1}})[0].disabled,true);
});
