# Conversor MD

CLI local para convertir documentos a Markdown usando
[MarkItDown](https://github.com/microsoft/markitdown).

## Principios

- Minima complejidad que resuelve el problema con calidad, control y costo eficiente.
- Responsabilidades separadas por modulo.
- Seguridad por defecto: solo archivos locales, sin URLs.
- Azure Document Intelligence es opcional y explicito porque puede generar costo.
- Sin sobrescritura accidental salvo que se use `--overwrite`.

## Requisitos

- Python 3.12 o superior.
- `pip`.
- Opcional: recurso de Azure Document Intelligence para mejorar layout/tablas en PDF.

## Instalacion

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

Para instalar solo dependencias de ejecucion:

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

## Carpetas De Trabajo

Por defecto, si no se indica una ruta, la CLI lee desde `input/` y escribe en
`output/`.

Estas carpetas estan ignoradas por Git para evitar versionar documentos de
entrada o Markdown generado.

## Uso

Convertir todo lo que exista en `input/` hacia `output/`:

```powershell
conversor-md
```

Convertir un archivo y escribirlo en `output/`:

```powershell
conversor-md input\documento.pdf
```

Convertir un archivo hacia una carpeta especifica:

```powershell
conversor-md input\documento.pdf --output salida
```

Convertir un archivo hacia un `.md` especifico:

```powershell
conversor-md input\documento.pdf --output salida\documento.md
```

Convertir una carpeta:

```powershell
conversor-md input --output output
```

Convertir una carpeta recursivamente:

```powershell
conversor-md input --recursive --output output
```

Permitir sobrescritura:

```powershell
conversor-md input --recursive --output output --overwrite
```

Filtrar extensiones:

```powershell
conversor-md input --recursive --extensions pdf,docx,html
```

Procesar una carpeta con concurrencia acotada:

```powershell
conversor-md input --recursive --output output --workers 2
```

`--workers` usa `1` por defecto. Si usas Azure Document Intelligence, empieza con
`--workers 1` para controlar costo, cuota y consumo del servicio.

Contrato de `--output`:

- Con entrada de archivo y `--output archivo.md`, escribe exactamente ese archivo.
- Con entrada de archivo y `--output carpeta`, escribe `carpeta\nombre.md`.
- Con entrada de archivo, `--output` no debe terminar en extensiones distintas de `.md`.
- Con entrada de carpeta, `--output` siempre debe ser una carpeta.

## Azure Document Intelligence

MarkItDown usa Azure Document Intelligence con `prebuilt-layout` y salida
Markdown cuando se habilita `--use-docintel`. Esto puede mejorar tablas y layout
en PDFs complejos.

La API key debe configurarse por variable de entorno. No se pasa por argumento.
El repositorio incluye `.env.example` con valores dummy. Copialo como `.env` y
reemplaza los valores en tu maquina local. El archivo `.env` esta ignorado por
Git. La CLI carga `.env` automaticamente al iniciar y no sobrescribe variables
de entorno ya definidas en el sistema.

Variables requeridas cuando se usa `--use-docintel`:

- `AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT`
- `AZURE_DOCUMENT_INTELLIGENCE_KEY`

Tambien se acepta `AZURE_API_KEY` como alias de compatibilidad.

Crear `.env` desde la plantilla:

```powershell
Copy-Item .env.example .env
```

Edita `.env` con tus valores reales y ejecuta:

```powershell
conversor-md input --recursive --output output --use-docintel
```

Tambien puedes pasar el endpoint por argumento:

```powershell
conversor-md input --recursive --output output --use-docintel --docintel-endpoint "https://tu-recurso.cognitiveservices.azure.com/"
```

## Pruebas

```powershell
pytest
```

Para congelar un entorno local reproducible de forma opcional:

```powershell
python -m pip freeze > requirements-lock.txt
```

## Estructura

- `src/conversor_md/cli.py`: argumentos, validacion y salida al usuario.
- `src/conversor_md/converter.py`: adaptador de MarkItDown.
- `src/conversor_md/files.py`: descubrimiento de archivos y rutas de salida.
- `src/conversor_md/models.py`: modelos simples.
- `tests/`: pruebas unitarias e integracion minima.
