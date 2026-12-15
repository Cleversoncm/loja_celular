#!/bin/bash
mkdir -p ~/backups_uti_celular
cp ~/loja_celular/dados/loja_celular.db ~/backups_uti_celular/loja_celular_$(date +%Y-%m-%d_%H%M).db
ls -t ~/backups_uti_celular/*.db | tail -n +8 | xargs -r rm --
