# Añadir otro repositorio de GitHub como submodule

## 1. Añadir el submodule

Sitúate en la carpeta concreta y clona:

```bash
cd knowledge-base/ardupilot
git submodule add <url-del-repo>
```

Esto clona el otro repo dentro de la carpeta indicada y crea o actualiza el archivo `.gitmodules` con esa información.

## 2. Confirmar el cambio en tu repo principal

Desde la raíz del repositorio:

```bash
git add .gitmodules knowledge-base/ardupilot/nombre-repo
git commit -m "chore: add nombre-repo submodule"
git push
```

Esto es importante: añadir el submodule no basta, hay que hacer commit para que quede registrado.

## 3. Excluir el submodule de la vigilancia de VSCode

VSCode vigila los ficheros del workspace para enterarse de los cambios que se hacen fuera del editor, por ejemplo cuando un agente de IA modifica un documento. En Linux esa vigilancia tiene un límite de ficheros, y cada submodule suma muchos. Cuando se alcanza el límite, los documentos abiertos dejan de actualizarse solos y hay que cerrarlos y volver a abrirlos para ver los cambios.

Para evitarlo, añade la carpeta del submodule a `files.watcherExclude` en `.vscode/settings.json`:

```json
"files.watcherExclude": {
  "knowledge-base/ardupilot/*/**": true
}
```

Después, recarga la ventana con el comando "Developer: Reload Window" para que VSCode aplique el cambio.

## Clonar un repo que ya tiene submodules

Para quien clone tu repo después (o tú mismo en otro PC):

```bash
git clone --recurse-submodules <tu-repo-principal>
```

Si ya lo clonaste sin esa opción, las carpetas de los submodules aparecerán vacías. Para rellenarlas, desde la raíz del repositorio:

```bash
git submodule update --init --recursive
```
