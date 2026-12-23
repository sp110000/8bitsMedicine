// Adapter for meSpeak 1.9.7.1. Run in a private folder containing trusted
// mespeak.js, mespeak_config.json, es-la.json and key.json. No network.
const fs=require('node:fs'),vm=require('node:vm');
const marks=[];
const ctx=vm.createContext({location:{href:"file:"},XMLHttpRequest:class {
 open(m,u){this.responseText=JSON.stringify(u)}
 send(){this.readyState=4;this.status=200;this.onreadystatechange()}
},console:{log:()=>{}},addEventListener:()=>{},document:{createElement:()=>({})},navigator:{userAgent:""},atob,btoa,marks});
const src=fs.readFileSync("mespeak.js","utf8")
 .replaceAll('HEAP32[((_option_phoneme_events)>>2)]','1')
 .replace('function __Z11MarkerEventijiPh($type,$char_position,$value,$out_ptr){',
 s=>s+'if($type===7)marks.push([(HEAP32[_samples_total>>2]+($out_ptr-HEAP32[_out_start>>2])/2)/22050,String.fromCharCode($value&255,$value>>8&255,$value>>16&255,$value>>24&255).replace(/\\x00/g,"")]);');
const json=p=>JSON.parse(fs.readFileSync(p));
vm.runInContext("var self=this,window=this;"+src+";meSpeak.loadConfig("+JSON.stringify(json('mespeak_config.json'))+");meSpeak.loadVoice("+JSON.stringify(json('es-la.json'))+");",ctx);
fs.mkdirSync('take',{recursive:true});
json('key.json').forEach(([t,who,words],i)=>{
 marks.length=0;
 const opts={rawdata:'array',voice:'es-la',speed:who?145:143,pitch:who?55:30,variant:who?'f3':'m3'};
 const buf=Buffer.from(ctx.meSpeak.speak(words,opts));
 if(!marks.length)throw Error("No phoneme events");
 fs.writeFileSync('take/'+i+'.wav',buf);
 fs.writeFileSync('take/'+i+'.json',JSON.stringify(marks));
});
