#!/bin/bash
cd "$(dirname "$0")"
if [ ! -f "demo_data/club_girassol_demo_template.db" ]; then
  echo "Template de dados nao encontrado."
  read -n 1 -s -r -p "Pressione qualquer tecla para sair..."
  exit 1
fi
rm -f demo_data/club_girassol_demo.db
rm -f demo_data/club_girassol_demo.db-wal
rm -f demo_data/club_girassol_demo.db-shm
rm -f demo_data/.demo_secrets.json
rm -rf demo_data/storage demo_data/backups
cp demo_data/club_girassol_demo_template.db demo_data/club_girassol_demo.db
echo "Dados da demonstracao resetados."
echo "Inicie novamente por Iniciar_Club_Girassol_Demo.command."
read -n 1 -s -r -p "Pressione qualquer tecla para sair..."
