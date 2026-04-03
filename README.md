# CUA NT8

MVP local para:

- Fase 0: detectar la ventana principal de NinjaTrader NT8 y mapear el workspace.
- Fase 1: capturar los 4 charts del layout descrito y guardarlos con nombres consistentes.

## Requisitos

- Windows con NinjaTrader NT8 abierto y visible.
- Python 3.13+.

## Instalacion

```powershell
python -m pip install -e .
```

## Uso rapido

1. Abre NinjaTrader NT8 en el workspace correcto.
2. Ejecuta deteccion:

```powershell
python -m cua_nt8 detect
```

Si quieres inspeccionar primero las ventanas visibles:

```powershell
python -m cua_nt8 list-windows
```

3. Ejecuta captura:

```powershell
python -m cua_nt8 capture --asset ES
```

4. Ejecuta el flujo completo:

```powershell
python -m cua_nt8 mvp --asset ES
```

5. Ejecuta el flujo unificado por activo, con foto antes y despues del movimiento del semanal:

```powershell
python -m cua_nt8 scenario NQ ZT
```

## Archivos generados

- Deteccion y overlays: `data/runs/<run-id>/`
- Capturas: `data/captures/<YYYY-MM-DD>/`
- Metadata SQLite: `data/nt8-cua.sqlite`

## Configuracion del workspace

El layout base vive en [config/workspace.json](C:\Users\manti\Documents\apps\cua-nt8\config\workspace.json).

Este MVP asume:

- `Market Analyzer` como ventana separada en el lado izquierdo.
- 4 ventanas `Chart - ...` visibles y ordenadas en grid 2x2.
- `annual` arriba izquierda.
- `quarterly` arriba derecha.
- `monthly` abajo izquierda.
- `weekly` abajo derecha.

Si los margenes no coinciden exactamente con tu NT8, ajusta las proporciones del JSON en lugar de tocar el codigo.

## Ajustes utiles para pruebas

Forzar un patron de titulo distinto:

```powershell
python -m cua_nt8 detect --title-pattern "ES 06-26"
```

Ejecutar el MVP completo con activo forzado:

```powershell
python -m cua_nt8 mvp --asset ES
```

Ejecutar la secuencia completa para varios activos:

```powershell
python -m cua_nt8 scenario NQ ZT --weekly-bars-back 65
```

Nota del MVP:

- En esta version la seleccion de activo intenta primero click izquierdo sobre la fila visible del `Market Analyzer` usando OCR local del panel izquierdo.
- Si algun chart queda desfasado despues de ese click, el flujo lo corrige de forma individual para que las cuatro temporalidades queden alineadas antes de capturar.
- El comando `scenario` guarda solo la foto combinada de las cuatro temporalidades `before` y `after` por activo.
- Antes de cada foto, espera a que no aparezca `Loading` en los charts.

Ejemplos de especificacion aceptados:

```powershell
python -m cua_nt8 scenario NQ ZT
python -m cua_nt8 scenario NQJ26 ZTJ26
python -m cua_nt8 scenario NQJUN26 ZTJUN26
```
