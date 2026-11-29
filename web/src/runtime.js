// Credentials stay in this tab's memory and never enter URLs or browser storage.
let owner='';
export const authenticate=token=>{owner=token.trim();};
export async function request(path,body,credential=owner){
  const res=await fetch('/api/'+path,{method:body===undefined?'GET':'POST',cache:'no-store',
    headers:{Authorization:'Bearer '+credential,'Content-Type':'application/json'},
    ...(body===undefined?{}:{body:JSON.stringify(body)})});
  const data=await res.json();
  if(!res.ok){const error=new Error(data.detail||'Bank request failed');error.status=res.status;throw error;}
  return data;
}
export const runtimeProvider={async load(){
 const data=await request('workspace');
 return {...data,status:'ready'};
}};
