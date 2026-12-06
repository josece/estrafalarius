---
title: "Controla Amarok, XMMS y Rythmbox vía Bluetooth con tu celular"
date: 2007-05-17T14:41:59-05:00
lastmod: 2007-05-17T14:55:37-05:00
slug: "controla-amarok-via-bluetooth-con-tu-celular"
url: "/controla-amarok-via-bluetooth-con-tu-celular/"
categories:
  - "Música"
  - "Tecnología"
category_paths:
  - "/category/musica/"
  - "/category/tecnologia/"
description: "Hace unos días encontre un programa de nombre Remuco que nos sirve para usar nuestro celular como si fuera un control remoto y poder manejar Amarok , XMMS y…"
author: "Oscar Dávila"
authors:
  - "odavilar"
wp_id: 181
---
Hace unos días encontre un programa de nombre [**Remuco**](http://remuco.sourceforge.net) que nos sirve para usar nuestro celular como si fuera un control remoto y poder manejar [**Amarok**](http://amarok.kde.org/)**,** [**XMMS**](http://www.xmms.org/) y [**Rythmbox**](http://www.gnome.org/projects/rhythmbox/) desde el. Lo probé y creanme, funciona de maravilla.

Para ver sus características y como instalarlo click en continuar leyendo.

Por medio de el podremos:

- Cambiar a la siguiente o anterior canción en la lista de reproducción.
- Ir a una posición específica en la lista de reproducción.
- Ajustar el volumen.
- Calificar la canción que estamos escuchando.
- Controlar el estado de reproducción. (Reproducir, pausar y parar)

Remuco tambien muestra información sobre la lista de reproducción como:

- Meta data de la canción en curso (artista, título, ...)
- Lista de reproducción actual.
- Meta data de todas las canciones en la lista de reproducción.
- El estado de reproducción (si esta reproduciendo, pausado y detenido)
- El modo de reproducción (repetir o aleatorio)

Remuco..

- Puede ser usado con varios dispositivos simultaneamente.
- Puede ser usado con cualquier dispositivo que soporte J2ME (CLDC ≥ 1.0 and MIDP ≥ 1.0)
- Soporta un largo numero de reproductores de música.

Para utilizarlo es necesario descargar dos archivos, el [cliente](http://sourceforge.net/project/showfiles.php?group_id=166515&package_id=192194&release_id=497587) y el [servidor](http://sourceforge.net/project/showfiles.php?group_id=166515&package_id=189362&release_id=495641).

El cliente hay que descomprimirlo, una vez hecho esto encontramos 3 carpetas, que son las interfaces, yo en lo personal prefiero **Simple**, entonces, seleccionas la interfaz que quieras y la mandas al celular, lo puedes pasar por bluetooth o con cable usb o como te convenga y después el servidor hay que instalarlo, al instalar el servidor nos pedira que tengamos instalado *python-dcop*, así que si no lo tenemos habrá que instalarlo.

Una vez esto realizado, para ejecutar remuco se utiliza el comando

`$ remuco-nombre_de_tu_reproductor`

Ahora usando el cliente ya en el celular nos conectamos a la computadora y nos encontraremos con la interfaz elegida y lista para controlar nuestro reproductor favorito. Para saber más puedes visitar la [página oficial de Remuco](http://remuco.sourceforge.net).

Vía [El Módem](http://www.elmodem.com/archivo/2007/04/04/controlar-amarok-via-bluetooth-con-nuestro-celular/)
