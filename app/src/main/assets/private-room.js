// The invite contains a random key. Only the public room ID goes into MQTT topics.
const privateCode = /^([A-F0-9]{16})-([A-F0-9]{64})$/;
function makeInvite() {
  const hex = size => Array.from(crypto.getRandomValues(new Uint8Array(size)),
    b=>b.toString(16).padStart(2,'0')).join('').toUpperCase();
  return hex(8)+'-'+hex(32);
}
function roomKey(secret) {
  const raw = Uint8Array.from(secret.match(/../g), pair=>parseInt(pair,16));
  return crypto.subtle.importKey('raw',raw,'AES-GCM',false,['encrypt','decrypt']);
}
async function sealRoom(key,topic,data) {
  const iv=crypto.getRandomValues(new Uint8Array(12));
  const encrypted=await crypto.subtle.encrypt({name:'AES-GCM',iv,additionalData:new TextEncoder().encode(topic)},await key,data);
  const result=new Uint8Array(iv.length+encrypted.byteLength);
  result.set(iv);result.set(new Uint8Array(encrypted),iv.length);
  return result;
}
async function openRoom(key,topic,data) {
  return new Uint8Array(await crypto.subtle.decrypt({
    name:'AES-GCM',iv:data.subarray(0,12),additionalData:new TextEncoder().encode(topic)
  },await key,data.subarray(12)));
}
