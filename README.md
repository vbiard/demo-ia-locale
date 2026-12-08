# IA locale pour un café : questions sur les ventes et recherche dans des documents

[![vLLM](https://img.shields.io/badge/vLLM-30A2FF?logo=vllm&logoColor=white)](https://docs.vllm.ai)
[![Qwen](https://img.shields.io/badge/Qwen3.5-615CED?logo=qwen&logoColor=white)](https://huggingface.co/Qwen)
[![Open WebUI](https://img.shields.io/badge/Open%20WebUI-000000)](https://github.com/open-webui/open-webui)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

Démonstration de la prestation
[IA locale](https://valentinbiard.fr/prestations#%F0%9F%A4%96-ia-locale),
présentée sur [valentinbiard.fr](https://valentinbiard.fr/demonstrations/ia-locale).
Ce dépôt contient quatre parties, dont les deux dernières sont en
préparation :

1. un modèle de langage open source, installé sur la machine du café, servi
   par vLLM ;
2. un assistant accessible depuis un navigateur, construit avec Open WebUI ;
3. des réponses en français sur les ventes du café de la
   [démonstration Données](https://github.com/vbiard/demo-donnees), obtenues
   en interrogeant sa base de données, avec la requête SQL affichée dans
   chaque réponse ;
4. la recherche dans des documents du café, avec les passages utilisés cités
   dans chaque réponse.

## Assistant

L'assistant s'utilise depuis un navigateur, comme les assistants en ligne
les plus courants : on pose une question en français et la réponse
s'affiche au fur et à mesure. Chaque utilisateur a son compte et retrouve
ses conversations.

Le modèle de langage fonctionne sur la machine du café : les questions, les
réponses et les documents y restent. L'assistant est
[Open WebUI](https://github.com/open-webui/open-webui), une interface open
source largement utilisée. Le modèle peut être remplacé par un modèle plus
récent ou plus grand sans changer l'assistant.

## Contenu du dépôt

Pour installer ou modifier la démo :

| Élément | Contenu |
|---|---|
| [Documentation technique](docs/technique.md) | Installation, configuration et mesure des temps de réponse |
| [Services Docker](compose.yaml) | Serveur du modèle et assistant |
| [Configuration](.env.example) | Modèle, matériel (processeur ou GPU NVIDIA) et clés d'accès |
| [Mesure des temps de réponse](scripts/bench.py) | Délai avant la réponse et vitesse de génération |

## Contact

Valentin Biard, ingénieur data ·
[valentinbiard.fr](https://valentinbiard.fr) ·
[Contact](https://valentinbiard.fr/contact) ·
[LinkedIn](https://fr.linkedin.com/in/valentin-biard)
