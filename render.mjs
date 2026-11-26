// Three.js 离屏逐帧渲染；每帧采用确定性时间，不受电脑卡顿影响。
import puppeteer from 'puppeteer-core';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
const [dir,scene,w,h,frames]=process.argv.slice(2);
const width=Number(w),height=Number(h);
fs.mkdirSync(dir,{recursive:true});
const html=path.resolve('render.html');
const browser=await puppeteer.launch({executablePath:process.env.CHROME_BIN || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless:true,args:['--allow-file-access-from-files','--enable-webgl','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']});
try {
 const page=await browser.newPage();
 page.on('pageerror',e=>console.error(e.message));
 await page.setViewport({width,height,deviceScaleFactor:1});
 await page.goto(pathToFileURL(html).href+'?scene='+encodeURIComponent(pathToFileURL(path.resolve(scene)).href)+'&w='+width+'&h='+height);
 await page.waitForFunction('window.drawFrame !== undefined',{timeout:30000});
 for(let i=0;i<Number(frames);i++){
   const data=await page.evaluate((t)=>window.drawFrame(t),i/Number(process.argv[7]||30));
   fs.writeFileSync(path.join(dir,`frame-${String(i).padStart(6,'0')}.jpg`),Buffer.from(data.split(',')[1],'base64'));
   if(i%30===0)console.log('帧',i,'/',frames);
 }
} finally {await browser.close();}
