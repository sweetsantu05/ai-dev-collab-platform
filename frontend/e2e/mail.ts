/** Read only synthetic test mail from private local capture; never log tokens. */
import {execFileSync} from 'node:child_process';
import {readdir,readFile} from 'node:fs/promises';
import {join} from 'node:path';

export async function syntheticMailToken(email:string,purpose:'verify'|'reset') {
 const directory=process.env.TEST_MAIL_CAPTURE_DIR;
 if(directory){
  for(const file of await readdir(directory)){
   if(!file.endsWith('.json'))continue;
   const entry=JSON.parse(await readFile(join(directory,file),'utf8'));
   if(entry.to===email&&entry.purpose===purpose)return String(entry.token);
  }
 }else if(process.env.TEST_MAIL_CAPTURE_DOCKER==='1'){
  const reader="import os,sys,json;from pathlib import Path;entries=[json.loads(p.read_text()) for p in Path(os.environ['MAIL_CAPTURE_DIR']).glob('*.json')];print(next(e['token'] for e in entries if e['to']==sys.argv[1] and e['purpose']==sys.argv[2]))";
  return execFileSync('docker',['compose','--project-name',process.env.TEST_COMPOSE_PROJECT??'devcollab','exec','-T','backend','python','-c',reader,email,purpose],{encoding:'utf8'}).trim();
 }
 throw new Error('Synthetic mail fixture unavailable');
}
