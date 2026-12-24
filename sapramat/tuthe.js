// node tuthe.js <skel> <atlas> : tính tư thế đứng chờ của mô hình, in ra các mảnh cần vẽ (dùng chung bộ chạy của trang web)
const fs=require('fs');globalThis.window={};(0,eval)(fs.readFileSync(__dirname+'/web/spine.js','utf8'));
const S=window.Spine,d=S.doc(new Uint8Array(fs.readFileSync(process.argv[2]))),at=S.atlas(fs.readFileSync(process.argv[3],'utf8')),k=new S.Hinh(d);
k.tuthe(d.anims.idle?'idle':'',0);
process.stdout.write(JSON.stringify(k.manh(at).map(m=>m.na!==undefined?{na:m.na&&[...m.na]}:{P:[...m.P],U:m.U,I:[...m.I],m:m.m,k:m.toi,b:m.blend})));
