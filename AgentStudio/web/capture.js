document.querySelector('button').onclick=async()=>{
const area=document.querySelector('textarea')
const res=await fetch('/capture',{method:'POST',body:JSON.stringify({name:document.querySelector('input').value,image:area.value})})
const data=await res.json()
document.querySelector('#result').textContent=data.saved?'Salvato · '+document.querySelector('input').value:data.error
area.value=''
}
