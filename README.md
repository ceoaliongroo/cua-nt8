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
