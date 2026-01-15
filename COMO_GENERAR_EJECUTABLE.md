# Cómo Generar el Ejecutable de Ginnet Video Analyzer

Este documento describe los pasos necesarios para generar un archivo ejecutable (.exe) de la aplicación Ginnet Video Analyzer.

## Requisitos Previos

1. Python 3.13 instalado (o la versión utilizada en el proyecto)
2. Entorno virtual activado (`.venv`)
3. Todas las dependencias del proyecto instaladas desde `requirements.txt`

## Pasos para Generar el Ejecutable

### 1. Activar el Entorno Virtual

```powershell
cd "c:\Users\user\Documents\Proyectos\Ginnet\Ginnet-Video\02.desktop\ginnet_video_analyzer\ginnet_video_analyzer"
.\.venv\Scripts\Activate.ps1
```

### 2. Instalar PyInstaller

```powershell
pip install pyinstaller
```

### 3. Generar el Ejecutable

**IMPORTANTE**: Debido a las dependencias de PyTorch, se recomienda usar `--onedir` en lugar de `--onefile`:

```powershell
pyinstaller --name="GinnetVideoAnalyzer" --windowed --onedir --add-data "modelo;modelo" --icon=NONE main.py
```

#### Explicación de los Parámetros:

- `--name="GinnetVideoAnalyzer"`: Nombre del ejecutable resultante
- `--windowed`: Crea una aplicación de ventana (sin consola)
- `--onedir`: Genera una carpeta con el ejecutable y sus dependencias (recomendado para PyTorch)
- `--add-data "modelo;modelo"`: Incluye la carpeta `modelo` con el archivo `best.pt` (modelo YOLO)
- `--icon=NONE`: Sin icono personalizado (se puede cambiar si tienes un archivo .ico)
- `main.py`: Archivo principal de la aplicación

> **Nota sobre --onefile vs --onedir**: 
> - `--onefile` crea un solo archivo pero puede fallar con PyTorch en algunas PCs (error DLL c10.dll)
> - `--onedir` crea una carpeta con el .exe y las DLLs, es más compatible y confiable

### 4. Ubicación del Ejecutable

Una vez completado el proceso, encontrarás:

```
dist\GinnetVideoAnalyzer\
    ├── GinnetVideoAnalyzer.exe  (ejecutable principal)
    ├── modelo\                   (carpeta con el modelo YOLO)
    └── [múltiples DLLs y archivos de dependencias]
```

### 5. Distribución

**Para distribuir la aplicación**:

1. Comprime toda la carpeta `dist\GinnetVideoAnalyzer` en un ZIP
2. Distribuye el archivo ZIP
3. El usuario debe extraer todo el contenido y ejecutar `GinnetVideoAnalyzer.exe`

**Requisitos en la PC de destino**:

- Sistema operativo Windows 10/11 de 64 bits
- [Microsoft Visual C++ Redistributable 2015-2022](https://aka.ms/vs/17/release/vc_redist.x64.exe) (descargar e instalar si hay errores de DLL)
- NO se requiere instalar Python ni las dependencias

## Notas Importantes

1. **Tamaño de la Distribución**: La carpeta completa será grande (~2-3 GB) debido a que incluye PyTorch, OpenCV, YOLO y todas las dependencias.

2. **Modelo YOLO**: El modelo `best.pt` está incluido en la carpeta `modelo`. Si actualizas el modelo, debes regenerar el ejecutable.

3. **Tiempo de Compilación**: El proceso puede tardar varios minutos debido al tamaño de las librerías.

4. **Warnings**: Algunos warnings durante la compilación son normales (especialmente de PyTorch) y no afectan el funcionamiento.

5. **Antivirus**: Algunos antivirus pueden marcar el ejecutable como sospechoso. Esto es común con archivos generados por PyInstaller. Añade una excepción si es necesario.

6. **No mover archivos**: El usuario NO debe mover `GinnetVideoAnalyzer.exe` fuera de su carpeta, ya que necesita acceder a las DLLs que están en el mismo directorio.

## Solución de Problemas (durante compilación)
Verifica que todas las dependencias estén instaladas:
```powershell
pip install -r requirements.txt
```

### Error: "modelo/best.pt not found" (durante compilación)
Asegúrate de que la carpeta `modelo` y el archivo `best.pt` existen en el directorio del proyecto antes de compilar.

### Error: "Error loading c10.dll" o "DLL initialization routine failed" (en PC destino)
Este es el error más común. Soluciones:

1. **Instalar Visual C++ Redistributable** (solución recomendada):
   - Descarga: https://aka.ms/vs/17/release/vc_redist.x64.exe
   - Instala en la PC donde se ejecutará el programa

2. **Recompilar con --onedir** (ya incluido en estas instrucciones):
   ```powershell
   pyinstaller --name="GinnetVideoAnalyzer" --windowed --onedir --add-data "modelo;modelo" main.py
   ```

3. **Verificar que todos los archivos están extraídos**:
   - No ejecutar el .exe directamente desde el ZIP
   - Extraer toda la carpeta completa antes de ejecutar

### El ejecutable no abre (sin mensaje de error)dir --add-data "modelo;modelo" --icon=NONE main.py
```

## Para Crear un Instalador (Opcional)

Si deseas crear un instalador profesional, puedes usar:
- **Inno Setup** (gratuito): https://jrsoftware.org/isinfo.php
- **NSIS**: https://nsis.sourceforge.io/
- **Advanced Installer** (versión gratuita disponible)

Estos programas pueden empaquetar toda la carpeta `dist\GinnetVideoAnalyzer` en un instalador .exe profesional.Ejecuta desde PowerShell para ver mensajes de error:
   ```powershell
   cd dist\GinnetVideoAnalyzer
   .\GinnetVideoAnalyzer.exe
   ```
2. Verifica que todas las DLLs necesarias están en la carpeta
3. Revisa el archivo `warn-GinnetVideoAnalyzer.txt` en la carpeta `build`

### El ejecutable abre pero no carga el modelo
Verifica que la carpeta `modelo` está dentro de `dist\GinnetVideoAnalyzer\` y contiene `best.pt
2. Verifica que todas las DLLs necesarias están incluidas
3. Revisa el archivo `warn-GinnetVideoAnalyzer.txt` en la carpeta `build`

## Archivos Generados Durante la Compilación

- `build/`: Carpeta con archivos temporales de compilación (puede eliminarse)
- `dist/`: Carpeta con el ejecutable final
- `GinnetVideoAnalyzer.spec`: Archivo de especificación de PyInstaller (puede usarse para futuras compilaciones)

## Comando Rápido (Desde el Entorno Virtual)

```powershell
.\.venv\Scripts\pyinstaller.exe --name="GinnetVideoAnalyzer" --windowed --onefile --add-data "modelo;modelo" --icon=NONE main.py
```

---

**Última actualización**: Enero 2026
**Versión de PyInstaller utilizada**: 6.18.0
