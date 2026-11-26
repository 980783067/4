// 示例场景：齿轮转动，展示相邻齿轮反向旋转（示意，不是精确渐开线模型）。
export function createScene(T,w,h){
 const scene=new T.Scene();scene.background=new T.Color(0x101b28);
 const camera=new T.PerspectiveCamera(38,w/h,.1,100);camera.position.set(0,3.4,11);camera.lookAt(0,0,0);
 scene.add(new T.HemisphereLight(0xdbeaff,0x263044,2.4));
 const light=new T.DirectionalLight(0xffffff,3);light.position.set(3,6,5);scene.add(light);
 const gears=[];
 for(let n=0;n<2;n++){
 const g=new T.Group();const mat=new T.MeshStandardMaterial({color:n?0xd6a24d:0x55a9d8,metalness:.68,roughness:.29});
 const body=new T.Mesh(new T.CylinderGeometry(1,1,.4,64),mat);body.rotation.x=Math.PI/2;g.add(body);
 for(let k=0;k<16;k++){const a=k*Math.PI/8;const m=new T.Mesh(new T.BoxGeometry(.26,.35,.42),mat);m.position.set(1.08*Math.sin(a),1.08*Math.cos(a),0);m.rotation.z=-a;g.add(m);}
 g.position.x=(n?1:-1)*1.17;scene.add(g);gears.push(g);}
 return {scene,camera,update(t){gears[0].rotation.z=t*1.2;gears[1].rotation.z=-t*1.2+Math.PI/16;}};
}
