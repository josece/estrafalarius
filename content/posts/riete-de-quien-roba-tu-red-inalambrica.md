---
title: "Ríete de quien roba tu red inalámbrica"
date: 2007-05-26T09:45:01-05:00
lastmod: 2007-05-26T10:18:49-05:00
slug: "riete-de-quien-roba-tu-red-inalambrica"
url: "/riete-de-quien-roba-tu-red-inalambrica/"
description: "Pete Stevens encontró una manera para dividir su red en 2 partes, y así mientras el puede navegar perfectamente, la otra parte no navega tan bien, pues a…"
featured_image: "/wp-content/uploads/2007/05/shot12.png"
author: "Oscar Dávila"
authors:
  - "odavilar"
wp_id: 292
---
Pete Stevens encontró una manera para dividir su red en 2 partes, y así mientras el puede navegar perfectamente, la otra parte no navega tan bien, pues a traves del siguiente script voltea sus imagenes.

`#!/usr/bin/perl

$|=1;

$count = 0;

$pid = $$;

while (<>) {

chomp $_;

if ($_ =~ /(.*\.jpg)/i) {

$url = $1;

system("/usr/bin/wget", "-q", "-O","/space/WebPages/images/$pid-$count.jpg", "$url");

system("/usr/bin/mogrify", "-flip","/space/WebPages/images/$pid-$count.jpg");

print "http://127.0.0.1/images/$pid-$count.jpg\n";

}

elsif ($_ =~ /(.*\.gif)/i) {

$url = $1;

system("/usr/bin/wget", "-q", "-O","/space/WebPages/images/$pid-$count.gif", "$url");

system("/usr/bin/mogrify", "-flip","/space/WebPages/images/$pid-$count.gif");

print "http://127.0.0.1/images/$pid-$count.gif\n";

}

else {

print "$_\n";;

}

$count++;

}`

Y ellos ven así:

[![shot12.png](/wp-content/uploads/2007/05/shot12.thumbnail.png)](/wp-content/uploads/2007/05/shot12.png "shot12.png")

Además no solo puede voltear sus imagenes, sino también puede hacer que la página que ven se vea como con un blur.

La explicación completa en: [Upside-Down-Ternet](http://www.ex-parrot.com/~pete/upside-down-ternet.html)

Vía [The Inquirer](http://es.theinquirer.net/2007/05/26/riete_de_ese_vecino_que_te_gor.html)
