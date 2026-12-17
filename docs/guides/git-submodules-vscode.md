# Añadir otro repositorio de GitHub como submodule

## 1. Añadir el submodule

Desde la raíz del repositorio:

```bash
git submodule add <url-del-repo> subrepos/nombre-repo
```

O, mucho mejor, si quieres elegir la carpeta y que el nombre sea el mismo que se crearía al clonar, sitúate en la carpeta concreta y clona:

```bash
cd knowledge-base/isbe
git submodule add <url-del-repo>
```

Esto clona el otro repo dentro de la carpeta indicada (`subrepos/nombre-repo` en el primer caso, `knowledge-base/isbe/nombre-repo` en el segundo) y crea o actualiza el archivo `.gitmodules` con esa información.

## 2. Confirmar el cambio en tu repo principal

Desde la raíz del repositorio:

```bash
git add .gitmodules knowledge-base/isbe/nombre-repo
git commit -m "chore: add nombre-repo submodule"
git push
```

Esto es importante: añadir el submodule no basta, hay que hacer commit para que quede registrado.

## 3. Excluir el submodule de la vigilancia de VSCode

VSCode vigila los ficheros del workspace para enterarse de los cambios que se hacen fuera del editor, por ejemplo cuando un agente de IA modifica un documento. En Linux esa vigilancia tiene un límite de ficheros, y cada submodule suma muchos. Cuando se alcanza el límite, los documentos abiertos dejan de actualizarse solos y hay que cerrarlos y volver a abrirlos para ver los cambios.

Para evitarlo, añade la carpeta del submodule a `files.watcherExclude` en `.vscode/settings.json`:

```json
"files.watcherExclude": {
  "knowledge-base/isbe/nombre-repo/**": true
}
```

Si la carpeta que lo contiene ya está excluida con un patrón como `knowledge-base/isbe/*/**`, el submodule nuevo queda cubierto y no hace falta añadir nada. Ese patrón excluye todas las subcarpetas, pero sigue vigilando los ficheros que están sueltos en `knowledge-base/isbe`.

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
