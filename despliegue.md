# Resumen del despliegue en Ubuntu

## Esquema

Nginx recibe las solicitudes en el puerto `8080` y las enruta según la ruta:

| Ruta pública | Aplicación | Servicio | Puerto interno |
|---|---|---|---:|
| `https://tea.ups.edu.ec/` | PA: Express + Flutter | `icc-lala.service` | `127.0.0.1:18080` |
| `https://tea.ups.edu.ec/eventos/` | PC: Next.js | `icc-eventos.service` | `127.0.0.1:18081` |

La ruta `/eventos/` también requiere compilar Next.js con `basePath=/eventos`. El bot de Telegram no usa Nginx ni un puerto web; todavía no tiene servicio systemd configurado.

## Nginx

**Configuración del sitio:**

```text
/etc/nginx/sites-available/tea.ups.edu.ec
```

El sitio habilitado suele apuntar a ese archivo desde:

```text
/etc/nginx/sites-enabled/tea.ups.edu.ec
```

Nginx escucha en `8080`. La regla `/` envía las solicitudes a PA en `127.0.0.1:18080`; la regla `/eventos/` debe enviarlas a PC en `127.0.0.1:18081`.

Comprobar configuración y recargar después de editar:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

Consultar estado y logs:

```bash
sudo systemctl status nginx --no-pager
sudo tail -f /var/log/nginx/tea-access.log
sudo tail -f /var/log/nginx/tea-error.log
```

El comando histórico:

```bash
sudo rm -f /etc/nginx/sites-enabled/default
```

elimina el enlace de la configuración predeterminada para evitar que interfiera. No hace falta repetirlo si ya se eliminó.

## PA: Express + Flutter

**Proyecto:**

```text
/home/usrlala/Documents/LALA2023/lala-server
```

**Servicio:**

```text
icc-lala.service
```

**Archivo de unidad:**

```text
/etc/systemd/system/icc-lala.service
```

La aplicación escucha internamente en `127.0.0.1:18080`; Nginx publica su contenido en `/`.

Comandos:

```bash
sudo systemctl status icc-lala --no-pager
sudo systemctl is-enabled icc-lala
sudo systemctl is-active icc-lala
sudo systemctl restart icc-lala
sudo systemctl enable icc-lala
```

Probar desde el servidor a través de Nginx:

```bash
curl -sS -o /dev/null -w 'Nginx → PA: HTTP %{http_code}\n' \
  -H 'Host: tea.ups.edu.ec' http://127.0.0.1:8080/
```

Editar la unidad requiere recargar systemd antes de reiniciar:

```bash
sudo nano /etc/systemd/system/icc-lala.service
sudo systemctl daemon-reload
sudo systemctl restart icc-lala
```

## PC: Next.js

**Proyecto:**

```text
/opt/icc-eventos
```

**Servicio:**

```text
icc-eventos.service
```

**Archivo de unidad:**

```text
/etc/systemd/system/icc-eventos.service
```

**Archivo protegido de variables del servicio:**

```text
/etc/icc-eventos.env
```

El servicio debe iniciar Next.js en `127.0.0.1:18081`. Nginx publica esa aplicación en `/eventos/`.

En `/etc/icc-eventos.env`, la configuración pública debe incluir:

```env
APP_BASE_URL=https://tea.ups.edu.ec/eventos
NEXT_PUBLIC_BASE_PATH=/eventos
```

La aplicación también tiene este archivo local:

```text
/opt/icc-eventos/.env.local
```

En este servidor se añadió ahí `NEXT_PUBLIC_BASE_PATH=/eventos` para que Next.js lo utilice durante la compilación. La salida `Environments: .env.local` confirma que Next detectó ese archivo. Mantén `.env.local` fuera de Git y no compartas sus secretos.

### Actualizar y compilar PC

```bash
cd /opt/icc-eventos
git status
git pull
npm run build
```

El comando `npm run build` debe ejecutarse como `usrlala`, propietario de la compilación. El build más reciente que compartiste terminó correctamente.

Si cambias el archivo de unidad:

```bash
sudo nano /etc/systemd/system/icc-eventos.service
sudo systemctl daemon-reload
```

Si cambias `/etc/icc-eventos.env`, reinicia el servicio para que systemd cargue las variables nuevas:

```bash
sudo systemctl restart icc-eventos
```

Habilitar el servicio para que inicie con Ubuntu y arrancarlo ahora:

```bash
sudo systemctl enable --now icc-eventos
sudo systemctl status icc-eventos --no-pager
```

Probar el puerto interno:

```bash
curl -I http://127.0.0.1:18081/eventos/
```

Ver logs:

```bash
sudo journalctl -u icc-eventos -n 100 --no-pager
sudo journalctl -u icc-eventos -f
```

## Editar archivos

```bash
sudo nano /etc/nginx/sites-available/tea.ups.edu.ec
sudo nano /etc/systemd/system/icc-lala.service
sudo nano /etc/systemd/system/icc-eventos.service
sudo nano /etc/icc-eventos.env
nano /opt/icc-eventos/.env.local
```

Después de editar una unidad systemd:

```bash
sudo systemctl daemon-reload
```

Después de editar configuración de Nginx:

```bash
sudo nginx -t
sudo systemctl reload nginx
```

Después de editar variables del servicio:

```bash
sudo systemctl restart nombre-del-servicio
```

Después de cambiar código de Next.js:

```bash
cd /opt/icc-eventos
npm run build
sudo systemctl restart icc-eventos
```

## Comandos del historial y qué hacen

- `sudo systemctl enable --now nginx`: habilita Nginx al iniciar el servidor y lo arranca ahora.
- `sudo systemctl restart nginx`: reinicia Nginx; úsalo después de validar la configuración.
- `sudo nginx -t`: valida la sintaxis de la configuración de Nginx.
- `sudo systemctl enable icc-lala`: configura PA para que inicie automáticamente con Ubuntu.
- `systemctl is-enabled icc-lala`: consulta si PA está habilitado para iniciar al arrancar.
- `systemctl is-active icc-lala`: consulta si PA está corriendo ahora.
- `sudo systemctl daemon-reload`: hace que systemd vuelva a leer los archivos de unidades.
- `sudo systemctl enable --now icc-eventos`: habilita PC al inicio y lo arranca ahora.
- `source /etc/icc-eventos.env`: intenta cargar variables en la terminal actual; requiere permiso de lectura. El archivo está protegido, por eso `usrlala` obtuvo `Permission denied`.
- `git reset --hard @{u}`: descarta cambios locales rastreados y deja la rama igual que su rama remota. No lo ejecutes si necesitas conservar esos cambios.
- `git pull`: integra cambios del repositorio remoto; puede fallar si hay modificaciones locales que entran en conflicto.
- `nano /etc/nginx/sites-available/tea.ups.edu.ec`: abre el archivo para editarlo. Debe ejecutarse con `sudo`.
- `sudo /etc/nginx/sites-available/tea.ups.edu.ec`: no es un comando válido para editar; usa `sudo nano` como arriba.

## Secuencia habitual para actualizar PC

```bash
cd /opt/icc-eventos
git status
git pull
npm run build
sudo systemctl restart icc-eventos
sudo systemctl status icc-eventos --no-pager
sudo nginx -t
sudo systemctl reload nginx
```

La compilación finalizó correctamente, pero aún falta comprobar que `icc-eventos.service` esté activo y que `/eventos/` responda a través de Nginx.