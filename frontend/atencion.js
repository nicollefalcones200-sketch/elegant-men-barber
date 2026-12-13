const API='/api',formulario=document.getElementById('formAtencion'),selectorCliente=document.getElementById('cliente'),selectorServicio=document.getElementById('servicio'),campoPrecio=document.getElementById('precio'),tabla=document.getElementById('tablaAtenciones');let clientes=[],servicios=[];

async function iniciar(){
    const [rc,rs]=await Promise.all([fetch('/api/clientes'),fetch('/api/servicios')]);
    clientes=await rc.json();
    servicios=await rs.json();

    selectorCliente.innerHTML='<option value="">Seleccionar cliente</option>';
    clientes.forEach(c=>{
        const o=document.createElement('option');
        o.value=c.id;
        o.textContent=c.nombre+' '+c.apellido;
        selectorCliente.append(o);
    });

    selectorServicio.innerHTML='<option value="">Seleccionar servicio</option>';
    servicios.forEach(s=>{
        const o=document.createElement('option');
        o.value=s.id;
        o.textContent=s.nombre;
        selectorServicio.append(o);
    });

    await cargarAtenciones();
}

selectorServicio.addEventListener('change',()=>{
    const s=servicios.find(x=>String(x.id)===selectorServicio.value);
    campoPrecio.value=s?'$'+Number(s.precio).toFixed(2):'';
});

async function cargarAtenciones(f=''){
    const r=await fetch(`/api/atenciones?buscar=${encodeURIComponent(f)}`);
    const data=await r.json();

    tabla.replaceChildren();

    if(!data.length){
        tabla.innerHTML='<tr><td colspan="6">No hay atenciones registradas.</td></tr>';
        return;
    }

    data.forEach(a=>{
        const tr=document.createElement('tr');
        [a.cliente,a.servicio,'$'+Number(a.precio).toFixed(2),a.fecha,a.barbero,a.observaciones||'Sin observaciones'].forEach(v=>{
            const td=document.createElement('td');
            td.textContent=v;
            tr.append(td);
        });
        tabla.append(tr);
    });
}

formulario.addEventListener('submit',async ev=>{
    ev.preventDefault();

    const body={
        cliente_id:selectorCliente.value,
        servicio_id:selectorServicio.value,
        precio:Number(campoPrecio.value.replace('$','').trim()),
        fecha:document.getElementById('fecha').value,
        barbero:document.getElementById('barbero').value.trim(),
        observaciones:document.getElementById('observaciones').value.trim()
    };

    const r=await fetch('/api/atenciones',{
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify(body)
    });

    const d=await r.json();

    if(!r.ok)return alert(d.error);

    alert(d.mensaje);
    formulario.reset();
    campoPrecio.value='';
    document.getElementById('fecha').value=new Date().toISOString().slice(0,10);

    cargarAtenciones(document.getElementById('buscar').value);
});

document.getElementById('buscar').addEventListener('input',e=>cargarAtenciones(e.target.value));

document.getElementById('fecha').value=new Date().toISOString().slice(0,10);

iniciar().catch(e=>alert('Error de conexión: '+e.message));