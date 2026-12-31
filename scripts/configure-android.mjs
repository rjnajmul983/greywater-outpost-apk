import { readFile, writeFile } from 'node:fs/promises';
const path='android/app/src/main/AndroidManifest.xml';
let xml=await readFile(path,'utf8');
xml=xml.replace(/android:screenOrientation="[^"]+"/,'android:screenOrientation="landscape"');
if(!xml.includes('android:screenOrientation="landscape"')){
  xml=xml.replace(/<activity\b/, '<activity android:screenOrientation="landscape"');
}
if(!xml.includes('android.permission.INTERNET')){
  xml=xml.replace('</manifest>','  <uses-permission android:name="android.permission.INTERNET" />\n</manifest>');
}
await writeFile(path,xml);
console.log('Android manifest configured for landscape and Internet access.');
