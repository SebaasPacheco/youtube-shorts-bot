# YouTube Shorts Bot

Genera videos cortos del tipo «¿Qué pasaría si…?» de principio a fin en una PC con Windows: elige el tema según las tendencias del día, crea las imágenes, narra el guion y monta el video vertical con subtítulos.

Los modelos de IA se ejecutan en el propio equipo, sin servicios de pago. Internet solo se usa para consultar tendencias en la API de YouTube y, en ideas nuevas, datos de Wikipedia.

## Resultados

Videos creados por el programa. Haz clic en una imagen para abrir el video.

| El océano desapareciera | Una gaseosa frente a un faraón | Brasil desapareciera |
|:---:|:---:|:---:|
| [![Océano](resultados/el-oceano-desapareciera.jpg)](resultados/el-oceano-desapareciera.mp4) | [![Faraón](resultados/abrieras-una-gaseosa-frente-a-un-faraon.jpg)](resultados/abrieras-una-gaseosa-frente-a-un-faraon.mp4) | [![Brasil](resultados/brasil-desapareciera.jpg)](resultados/brasil-desapareciera.mp4) |
| **Te tragaras una moneda** | **El Perú nunca hubiera existido** | **Nunca dejaras de morderte las uñas** |
| [![Moneda](resultados/te-tragaras-una-moneda.jpg)](resultados/te-tragaras-una-moneda.mp4) | [![Perú](resultados/el-peru-nunca-hubiera-existido.jpg)](resultados/el-peru-nunca-hubiera-existido.mp4) | [![Uñas](resultados/nunca-dejaras-de-morderte-las-unas.jpg)](resultados/nunca-dejaras-de-morderte-las-unas.mp4) |

Son copias en 720p para que el repositorio sea ligero; el programa genera los originales en 1080 × 1920. Las imágenes son recreaciones hechas con IA.

## Cómo funciona

```mermaid
flowchart LR
    A[Tendencias de YouTube] --> B[Elección del tema]
    B --> C[Guion]
    C --> D[Imágenes]
    C --> E[Narración]
    D --> F[Montaje]
    E --> F
    F --> G[Video, textos y cronograma]
```

| Tarea | Herramienta |
|---|---|
| Elección del tema y guiones nuevos | Qwen3 4B con llama.cpp |
| Imágenes | Z-Image Turbo con stable-diffusion.cpp |
| Voz | Kokoro |
| Movimiento 3D | Depth Anything V2 Small |
| Montaje | OpenCV y FFmpeg |

La música y los efectos se generan por código, sin canciones de terceros.

## Instalación

Requisitos: Windows, Python 3.10 a 3.13 y una tarjeta NVIDIA de 4 GB o más.

```powershell
powershell -ExecutionPolicy Bypass -File instalar.ps1
```

El instalador descarga unos 7,5 GB de modelos y programas. Si se interrumpe, vuelve a ejecutarlo y continúa donde quedó.

### Clave de YouTube (opcional y gratuita)

1. Crea un proyecto en [Google Cloud Console](https://console.cloud.google.com).
2. En «API y servicios > Biblioteca», habilita **YouTube Data API v3**.
3. En «Credenciales», crea una clave de API y restríngela a esa API.
4. Guárdala en `datos/clave_youtube.txt`. Git ignora ese archivo.

Sin clave, el programa usa el último análisis de tendencias disponible.

## Uso

| Comando | Qué hace |
|---|---|
| `CREAR VIDEOS.bat` | Pregunta cuántos videos quieres y los crea |
| `.venv\Scripts\python.exe crear.py --cantidad 3` | Crea tres videos |
| `.venv\Scripts\python.exe crear.py --mis-ideas` | Usa solo las ideas de `datos/mis ideas.txt` |
| `.venv\Scripts\python.exe crear.py --rehacer oceano` | Rehace un video tras editar su guion |
| `.venv\Scripts\python.exe diario.py` | Elige el tema según las tendencias y crea el video del día |
| `powershell -ExecutionPolicy Bypass -File programar.ps1 -Hora 09:00` | Programa la ejecución diaria; `-Quitar` la desactiva |

Cada video tarda unos 11 minutos en calidad alta. Queda en `LISTOS PARA PUBLICAR/` junto con su título, descripción, etiquetas y fecha sugerida. La publicación se hace a mano.

La voz, el ritmo, la calidad y el horario se ajustan en `src/config.py`.

## Estructura

```
crear.py        crea videos a partir de los guiones
diario.py       analiza tendencias, elige el tema y crea el video del día
src/            guion, imágenes, voz, montaje, tendencias y entrega
datos/          guiones escritos e ideas propias
canal/          imagen de perfil y portada del canal
resultados/     videos de ejemplo
```

## Limitaciones

- El modelo que redacta guiones nuevos es pequeño y a veces inventa datos. Esos videos salen marcados con **REVISAR**.
- Solo funciona en Windows: usa el Programador de tareas y fuentes del sistema.
