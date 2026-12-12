#!/bin/bash
cd "$(dirname "$0")"
if [ ! -x "./ClubGirassol_Demo" ]; then
  echo "Executavel nao encontrado nesta pasta."
  read -n 1 -s -r -p "Pressione qualquer tecla para sair..."
  exit 1
fi
./ClubGirassol_Demo
