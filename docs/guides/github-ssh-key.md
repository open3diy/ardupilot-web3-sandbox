# Configurar una clave SSH de GitHub para un repositorio

## Crear la clave en local

```bash
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519_project -C "project"
cat ~/.ssh/id_ed25519_project.pub
```

Copia la clave pública que muestra el segundo comando.

## Añadir la clave en GitHub

1. Inicia sesión con la cuenta que tiene acceso al repositorio.
2. Abre Settings > SSH and GPG keys > New SSH key.
3. En Key type, elige Authentication Key.
4. Pega la clave pública completa y guarda.

## Configurar el repositorio local

Desde la carpeta del repositorio:

```bash
git config core.sshCommand "ssh -i ~/.ssh/id_ed25519_project -o IdentitiesOnly=yes"
git remote set-url origin git@github.com:open3diy/ardupilot-web3-sandbox.git
```

## Comprobar la conexión

```bash
ssh -i ~/.ssh/id_ed25519_project -o IdentitiesOnly=yes -T git@github.com
```

GitHub debe responder `Hi <cuenta>!` con el nombre de la cuenta correcta.
