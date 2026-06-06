# Guia Para Agentes IA

## Proposito

Este repositorio contiene una CLI local para convertir documentos a Markdown
usando MarkItDown. La aplicacion debe mantenerse simple, segura, testeable y de
bajo costo operativo.

## Principios

- Aplica SRP: cada modulo debe tener una responsabilidad clara.
- Prefiere cambios pequenos y verificables.
- Evita abstracciones prematuras.
- Usa la biblioteca estandar salvo que exista una necesidad clara.
- No aceptes URLs ni entradas remotas sin redisenio explicito de seguridad.
- Mantener Azure Document Intelligence como modo explicito porque puede generar costo.
- No agregues argumentos CLI para secretos; usa variables de entorno como `AZURE_API_KEY`.
- La CLI carga `.env` automaticamente con `python-dotenv` sin sobrescribir variables existentes.

## Arquitectura

- `src/conversor_md/cli.py`: parseo de argumentos, validacion, orquestacion y resumen.
- `src/conversor_md/converter.py`: configuracion de MarkItDown y conversion de archivos locales.
- `src/conversor_md/files.py`: extensiones soportadas, descubrimiento de archivos y rutas de salida.
- `src/conversor_md/models.py`: tipos simples compartidos.
- `tests/`: pruebas unitarias e integracion minima.

Para agregar formatos, actualiza `SUPPORTED_EXTENSIONS` en `files.py` y agrega
pruebas. Para cambiar reglas de destino, modifica `files.py` antes que la CLI.

## Flujo De Trabajo

Instalar entorno:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip install -e .
```

Ejecutar CLI:

```powershell
conversor-md
conversor-md input --recursive --output output
conversor-md input --recursive --output output --use-docintel
```

Ejecutar pruebas:

```powershell
pytest
```

## Carpetas Y Git

- `input/` es para documentos locales de prueba o trabajo.
- `output/` es para Markdown generado.
- Ambas carpetas estan ignoradas por Git.
- `.env.example` se versiona solo con valores dummy.
- `.env` contiene valores locales reales y esta ignorado por Git.
- No versionar `.venv`, caches, builds, documentos de usuario ni salidas generadas.
- Versionar solo codigo fuente, pruebas, documentacion y archivos de configuracion necesarios.

## Reglas Para IA

- Inspecciona el repo antes de editar.
- No reescribas modulos completos si un cambio pequeno resuelve el problema.
- Preserva compatibilidad de la CLI salvo que el usuario pida romperla.
- Agrega o actualiza pruebas cuando cambie comportamiento.
- Documenta decisiones relevantes en README o en este archivo.
- No introduzcas dependencias nuevas sin justificar valor frente a costo y complejidad.
- No uses `uv`; este repo usa flujo tradicional con `pip` y `requirements`.
- Nunca escribas secretos reales en `.env.example`, README, tests o codigo fuente.

## Criterios De Aceptacion

- Convierte un archivo unico a `.md`.
- Convierte carpetas con modo recursivo opcional.
- Reporta errores por archivo de forma clara.
- No sobrescribe archivos existentes sin `--overwrite`.
- Usa `input/` y `output/` como carpetas convencionales.
- Mantiene el codigo legible, testeable y con responsabilidades separadas.
