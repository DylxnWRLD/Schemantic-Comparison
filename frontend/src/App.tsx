
import { useState } from "react";

import Navbar from "./components/Navbar";
import Carga from "./pages/Carga";

function App() {
  // Archivos compartidos entre pantallas
  const [archivoA, setArchivoA] = useState<File | null>(null);
  const [archivoB, setArchivoB] = useState<File | null>(null);

  // Pantalla que se está mostrando
  const [paginaActual, setPaginaActual] = useState("Carga");

  return (
    <>
      <Navbar paginaActual={paginaActual} />

      <main>
        {paginaActual === "Carga" ? (
          <Carga
            archivoA={archivoA}
            archivoB={archivoB}
            setArchivoA={setArchivoA}
            setArchivoB={setArchivoB}
          />
        ) : (
          <div style={{ padding: "40px", textAlign: "center" }}>
            <h2>Pantalla de Extracción</h2>
            <p>Contenido pendiente de implementar.</p>

            <p>
              Esquema A: {archivoA?.name ?? "Sin archivo"}
            </p>

            <p>
              Esquema B: {archivoB?.name ?? "Sin archivo"}
            </p>
          </div>
        )}
      </main>

      {/* Botones temporales para comprobar el cambio de pantalla */}
      <div style={{ textAlign: "center", padding: "20px" }}>
        <button
          type="button"
          onClick={() => setPaginaActual("Carga")}
        >
          Ver Carga
        </button>

        <button
          type="button"
          onClick={() => setPaginaActual("Extracción")}
          style={{ marginLeft: "12px" }}
        >
          Ver Extracción
        </button>
      </div>
    </>
  );
}

export default App;
