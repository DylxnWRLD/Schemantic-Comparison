import { useRef, useState } from "react";
import type { Dispatch, SetStateAction } from "react";

import Navbar from "./components/Navbar";
import PantallaProceso from "./components/PantallaProceso";
import Carga from "./pages/Carga";
import Extraccion from "./pages/Extraccion";
import Resultados from "./pages/Resultados";

import type { EsquemaExtraido } from "./types/esquema";
import type { GrafoSerializado } from "./types/grafo";
import type { ResultadoComparacion } from "./types/comparacion";
import { compararEsquemasConProgreso, extraerEsquemasConProgreso } from "./services/api";
import type { EventoProgreso } from "./services/api";
import type { PasoProceso } from "./components/PantallaProceso";

type Pagina = "Carga" | "ProcesandoExtraccion" | "Extracción" | "ProcesandoComparacion" | "Resultados";

const DURACION_MINIMA = 3000;
function esperarTiempoMinimo(inicio: number): Promise<void> {
  return new Promise(resolve => setTimeout(resolve, Math.max(0, DURACION_MINIMA - (Date.now() - inicio))));
}
const PASOS_EXTRACCION = [
  { id: "validar_archivos", texto: "Validando archivos PDF" },
  { id: "interpretar_a", texto: "Interpretando esquema A" },
  { id: "interpretar_b", texto: "Interpretando esquema B" },
  { id: "modelar_a", texto: "Construyendo esquema A" },
  { id: "modelar_b", texto: "Construyendo esquema B" },
];
const PASOS_COMPARACION = [
  { id: "candidatas_relaciones", texto: "Comparando relaciones" },
  { id: "candidatas_atributos", texto: "Comparando atributos" },
  { id: "dependencias", texto: "Comparando dependencias referenciales y funcionales" },
  { id: "consolidacion_clasificacion", texto: "Consolidando y clasificando resultados" },
];
function crearPasos(definiciones: typeof PASOS_EXTRACCION, estados: Record<string, "actual" | "completado">): PasoProceso[] {
  return definiciones.map(({ id, texto }) => ({ texto, estado: estados[id] ?? "pendiente" }));
}
export default function App() {
  const [archivoA, setArchivoA] = useState<File | null>(null);
  const [archivoB, setArchivoB] = useState<File | null>(null);
  const [paginaActual, setPaginaActual] = useState<Pagina>("Carga");
  const [esquemaA, setEsquemaA] = useState<EsquemaExtraido | null>(null);
  const [esquemaB, setEsquemaB] = useState<EsquemaExtraido | null>(null);
  const [grafoA, setGrafoA] = useState<GrafoSerializado | null>(null);
  const [grafoB, setGrafoB] = useState<GrafoSerializado | null>(null);
  const [comparacion, setComparacion] = useState<ResultadoComparacion | null>(null);
  const [procesando, setProcesando] = useState(false);
  const [pasosExtraccion, setPasosExtraccion] = useState<Record<string, "actual" | "completado">>({});
  const [pasosComparacion, setPasosComparacion] = useState<Record<string, "actual" | "completado">>({});
  const [error, setError] = useState<string | null>(null);
  const controlador = useRef<AbortController | null>(null);
  const solicitudActual = useRef(0);

  function aplicarEvento(
    evento: EventoProgreso,
    actualizar: Dispatch<SetStateAction<Record<string, "actual" | "completado">>>,
  ) {
    actualizar(previos => ({ ...previos, [evento.paso]: evento.tipo === "inicio" ? "actual" : "completado" }));
  }
  function limpiarResultados() {
    setEsquemaA(null); setEsquemaB(null);
    setGrafoA(null); setGrafoB(null);
    setComparacion(null); setError(null);
  }
  function actualizarArchivoA(archivo: File | null) {
    setArchivoA(archivo); limpiarResultados();
  }
  function actualizarArchivoB(archivo: File | null) {
    setArchivoB(archivo); limpiarResultados();
  }
  function cancelarProceso() {
    solicitudActual.current += 1;
    controlador.current?.abort();
    controlador.current = null;
    setProcesando(false);
    setError(null);
    setPaginaActual(paginaActual === "ProcesandoExtraccion" ? "Carga" : "Extracción");
  }

  async function procesarEsquemas() {
    if (!archivoA || !archivoB || procesando) return;
    const id = ++solicitudActual.current;
    const abort = new AbortController();
    controlador.current = abort;
    setProcesando(true); setError(null); limpiarResultados();
    setPasosExtraccion({});
    const inicio = Date.now();
    setPaginaActual("ProcesandoExtraccion");
    try {
      const resultado = await extraerEsquemasConProgreso(
        archivoA, archivoB, evento => {
          if (id === solicitudActual.current) aplicarEvento(evento, setPasosExtraccion);
        }, abort.signal
      );
      await esperarTiempoMinimo(inicio);
      if (id !== solicitudActual.current) return;
      setEsquemaA(resultado.esquemaA); setEsquemaB(resultado.esquemaB);
      setGrafoA(resultado.grafoA); setGrafoB(resultado.grafoB);
      setPaginaActual("Extracción");
    } catch (e) {
      if (id !== solicitudActual.current) return;
      await esperarTiempoMinimo(inicio);
      if (id !== solicitudActual.current) return;
      setError(e instanceof Error ? e.message : "Error inesperado durante la extracción.");
      setPaginaActual("Carga");
    } finally {
      if (id === solicitudActual.current) {
        controlador.current = null;
        setProcesando(false);
      }
    }
  }

  async function confirmarExtraccion() {
    if (!esquemaA || !esquemaB || !grafoA || !grafoB || procesando) return;
    const id = ++solicitudActual.current;
    const abort = new AbortController();
    controlador.current = abort;
    setProcesando(true); setError(null); setComparacion(null);
    setPasosComparacion({});
    const inicio = Date.now();
    setPaginaActual("ProcesandoComparacion");
    try {
      const resultado = await compararEsquemasConProgreso(
        grafoA, grafoB, evento => {
          if (id === solicitudActual.current) aplicarEvento(evento, setPasosComparacion);
        }, abort.signal
      );
      await esperarTiempoMinimo(inicio);
      if (id !== solicitudActual.current) return;
      setComparacion(resultado);
      setPaginaActual("Resultados");
    } catch (e) {
      if (id !== solicitudActual.current) return;
      await esperarTiempoMinimo(inicio);
      if (id !== solicitudActual.current) return;
      setError(e instanceof Error ? e.message : "Error inesperado durante la comparación.");
      setPaginaActual("Extracción");
    } finally {
      if (id === solicitudActual.current) {
        controlador.current = null;
        setProcesando(false);
      }
    }
  }

  function regresar() {
    if (paginaActual === "ProcesandoExtraccion" || paginaActual === "ProcesandoComparacion") {
      cancelarProceso(); return;
    }
    if (paginaActual === "Resultados") setPaginaActual("Extracción");
    else if (paginaActual === "Extracción") setPaginaActual("Carga");
  }

  const enProceso = paginaActual === "ProcesandoExtraccion" || paginaActual === "ProcesandoComparacion";
  return <>
    <Navbar paginaActual={enProceso ? "Procesando" : paginaActual}
      volver={paginaActual !== "Carga" && !enProceso ? regresar : undefined} />
    <main>
      {paginaActual === "Carga" && <Carga archivoA={archivoA} archivoB={archivoB}
        setArchivoA={actualizarArchivoA} setArchivoB={actualizarArchivoB}
        procesarEsquemas={procesarEsquemas} procesando={procesando} error={error} />}
      {paginaActual === "ProcesandoExtraccion" && <PantallaProceso
        titulo="Iniciando extracción de elementos" subtitulo="Esto puede tardar unos segundos"
        pasos={crearPasos(PASOS_EXTRACCION, pasosExtraccion)} onCancelar={cancelarProceso} />}
      {paginaActual === "Extracción" && <>
        {error && <p role="alert" style={{ color: "#a21d1d", padding: "8px 32px" }}>{error}</p>}
        <Extraccion archivoA={archivoA} archivoB={archivoB} esquemaA={esquemaA}
          esquemaB={esquemaB} grafoA={grafoA} grafoB={grafoB}
          confirmarExtraccion={confirmarExtraccion} />
      </>}
      {paginaActual === "ProcesandoComparacion" && <PantallaProceso
        titulo="Iniciando comparación semántica" subtitulo="Esto puede tardar unos segundos"
        pasos={crearPasos(PASOS_COMPARACION, pasosComparacion)} onCancelar={cancelarProceso} />}
      {paginaActual === "Resultados" && <Resultados archivoA={archivoA} archivoB={archivoB}
        comparacion={comparacion} grafoA={grafoA} grafoB={grafoB} />}
    </main>
  </>;
}
