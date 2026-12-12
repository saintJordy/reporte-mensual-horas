"use strict";

/* Pantalla única: buscar, marcar turnos, generar */

const HORAS = { D: 12, N: 12, M: 6, T: 6, MN: 18 };
const NOMBRES = { D: "DIA", N: "NOCHE", M: "MAÑANA", T: "TARDE", MN: "MÑ/NOCHE" };

let turnoElegido = null;   // código seleccionado en la barra de jornadas
let turnos = {};           // { "1": "D", "4": "N", ... }

const $ = (id) => document.getElementById(id);

const calendario = $("calendario");
const avisoFlotante = $("aviso-flotante");

/* ------------------------------------------------------------------ avisos */

function avisar(mensaje, tipo = "ok", segundos = 3500) {
    avisoFlotante.textContent = mensaje;
    avisoFlotante.className = `flotante ${tipo}`;
    clearTimeout(avisar._t);
    avisar._t = setTimeout(() => avisoFlotante.classList.add("oculto"), segundos);
}

function mostrar(elemento, mensaje, tipo) {
    elemento.textContent = mensaje;
    elemento.className = `aviso ${tipo}`;
}

/* ------------------------------------------------------------------ calendario */

function pintarCalendario() {
    calendario.innerHTML = "";
    for (let dia = 1; dia <= 31; dia++) {
        const celda = document.createElement("button");
        celda.type = "button";
        celda.className = "dia" + (turnos[dia] ? " lleno" : "");
        celda.innerHTML = `<span class="num">${dia}</span>` +
                          `<span class="cod">${turnos[dia] ? NOMBRES[turnos[dia]].slice(0, 4) : "·"}</span>`;
        celda.title = `Día ${dia}: hacé clic para poner o quitar un turno`;
        celda.onclick = () => alternarDia(dia);
        calendario.appendChild(celda);
    }
    const cantidad = Object.keys(turnos).length;
    $("total-dias").textContent = cantidad;
    $("total-horas").textContent = Object.values(turnos).reduce((s, c) => s + HORAS[c], 0);
}

function alternarDia(dia) {
    if (!turnoElegido) {
        avisar("Primero elegí una jornada arriba (D, N, M, T o M/N)", "mal");
        return;
    }
    if (turnos[dia] === turnoElegido) delete turnos[dia];
    else turnos[dia] = turnoElegido;
    pintarCalendario();
}

/* ------------------------------------------------------------------ búsqueda */

let temporizador = null;

$("buscar").addEventListener("input", (evento) => {
    clearTimeout(temporizador);
    const texto = evento.target.value.trim();
    const caja = $("resultado-busqueda");
    if (texto.length < 3) { caja.classList.add("oculto"); return; }

    temporizador = setTimeout(() => buscar(texto), 300);
});

async function buscar(texto) {
    const caja = $("resultado-busqueda");
    try {
        const res = await fetch("/api/buscar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ texto })
        });
        const datos = await res.json();
        if (!res.ok) throw new Error(datos.detail);

        if (!datos.encontrado) {
            mostrar(caja, `No encontré a "${texto}" en la base de datos. ` +
                          `Podés cargar los datos a mano más abajo.`, "neutro");
            caja.classList.remove("oculto");
            return;
        }

        $("nombre").value = datos.nombre;
        $("cedula").value = datos.cedula;
        $("servicio").value = datos.servicio;
        mostrar(caja,
            `Listo: ${datos.nombre}. Cédula y servicio cargados. ` +
            `Su nombre se imprimirá en la línea de firma.`,
            "ok");
        caja.classList.remove("oculto");
    } catch (error) {
        mostrar(caja, error.message, "mal");
        caja.classList.remove("oculto");
    }
}

/* ------------------------------------------------------------------ generar */

$("btn-generar").onclick = async () => {
    const boton = $("btn-generar");
    boton.disabled = true;
    boton.textContent = "Generando...";
    try {
        const res = await fetch("/api/generar", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                nombre: $("nombre").value.trim(),
                cedula: $("cedula").value.trim(),
                servicio: $("servicio").value.trim(),
                mes: $("mes").value.trim(),
                turnos,
                extras: $("vobo").checked ? Object.keys(turnos) : []
            })
        });
        const datos = await res.json();
        if (!res.ok) throw new Error(datos.detail);
        avisar(`Listo: ${datos.total_horas} horas en ${datos.turnos} días. ` +
               `Guardado en ${datos.ruta.split(/[\\/]/).pop()}`, "ok", 6000);
    } catch (error) {
        avisar(error.message, "mal", 5000);
    } finally {
        boton.disabled = false;
        boton.textContent = "Generar PDF";
    }
};

/* ------------------------------------------------------------------ excel */

$("excel").onchange = async (evento) => {
    const archivo = evento.target.files[0];
    if (!archivo) return;

    const caja = $("resultado-excel");
    mostrar(caja, "Leyendo el archivo...", "neutro");
    caja.classList.remove("oculto");

    const datosFormulario = new FormData();
    datosFormulario.append("archivo", archivo);

    try {
        const res = await fetch("/api/excel", { method: "POST", body: datosFormulario });
        const datos = await res.json();
        if (!res.ok) throw new Error(datos.detail);

        archivo.turnosDe = datos.personas;
        const conTurnos = datos.personas.filter((p) => Object.keys(p.turnos).length);
        const sinCedula = datos.personas.filter((p) => !p.encontrada);

        let texto = `${datos.personas.length} personas en el archivo.`;
        if (conTurnos.length) texto += ` Cargá el Excel y se completan los turnos.`;
        if (sinCedula.length) texto += ` ${sinCedula.length} no están en la base de datos.`;

        mostrar(caja, texto, sinCedula.length ? "neutro" : "ok");
        $("btn-generar-todos").disabled = conTurnos.length === 0;

        if (conTurnos.length) {
            const primera = conTurnos[0];
            $("nombre").value = primera.nombre;
            $("cedula").value = primera.cedula || "";
            $("servicio").value = primera.servicio || "";
            turnos = { ...primera.turnos };
            pintarCalendario();
            avisar("Turnos cargados del Excel", "ok");
        }
    } catch (error) {
        mostrar(caja, error.message, "mal");
        $("btn-generar-todos").disabled = true;
    }
};

$("btn-generar-todos").onclick = async () => {
    const mes = $("mes").value.trim();
    if (!mes) { avisar("Escribí el mes primero", "mal"); $("mes").focus(); return; }

    const clave = prompt("Clave de administrador para generar todos:");
    if (!clave) return;

    const boton = $("btn-generar-todos");
    boton.disabled = true;
    boton.textContent = "Generando...";
    try {
        const res = await fetch("/api/generar-todos", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ mes, clave, turnos: { mes } })
        });
        const datos = await res.json();
        if (!res.ok) throw new Error(datos.detail);

        const fallidos = datos.resultados.filter((r) => r.estado === "error");
        let texto = `${datos.generados} de ${datos.total} PDFs generados.`;
        if (fallidos.length) texto += ` Fallaron: ${fallidos.map((f) => f.nombre).join(", ")}.`;
        avisar(texto, fallidos.length ? "mal" : "ok", 6000);
    } catch (error) {
        avisar(error.message, "mal", 5000);
    } finally {
        boton.disabled = false;
        boton.textContent = "Generar todos";
    }
};

/* ------------------------------------------------------------------ barra */

document.querySelectorAll(".jornada").forEach((boton) => {
    boton.onclick = () => {
        const yaEstaba = boton.classList.contains("activa");
        document.querySelectorAll(".jornada").forEach((b) => b.classList.remove("activa"));
        turnoElegido = yaEstaba ? null : boton.dataset.codigo;
        if (!yaEstaba) boton.classList.add("activa");
    };
});

$("btn-tema").onclick = () => {
    const html = document.documentElement;
    const oscuro = html.dataset.tema === "oscuro";
    html.dataset.tema = oscuro ? "claro" : "oscuro";
    $("btn-tema").textContent = oscuro ? "☾" : "☀";
};

$("btn-salir").onclick = async () => {
    if (!confirm("¿Cerrar la aplicación?")) return;
    try { await fetch("/api/salir", { method: "POST" }); } catch (e) { /* se apagó */ }
    document.body.innerHTML =
        `<div style="height:100vh;display:grid;place-content:center;text-align:center;gap:8px;
                     font-family:system-ui;color:#8fa3ba">
           <div style="font-size:40px">✓</div>
           <div style="font-size:19px;font-weight:600">Aplicación cerrada</div>
           <div style="font-size:14px">Ya podés cerrar esta pestaña.</div>
         </div>`;
};

/* ------------------------------------------------------------------ inicio */

pintarCalendario();
// El mes lo escribís vos a mano, no se autocompleta.
