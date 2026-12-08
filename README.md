# IA locale : questions sur les ventes d'un café et recherche dans des documents

[![vLLM](https://img.shields.io/badge/vLLM-30A2FF)](https://docs.vllm.ai)
[![Qwen](https://img.shields.io/badge/Qwen3.5-615CED)](https://huggingface.co/Qwen)
[![Open WebUI](https://img.shields.io/badge/Open%20WebUI-000000)](https://github.com/open-webui/open-webui)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

Démonstration de la prestation
[IA locale](https://valentinbiard.fr/prestations#%F0%9F%A4%96-ia-locale) :
un modèle de langage open source installé en local, qui répond à des
questions posées en français :

1. sur les ventes du café de la
   [démonstration Données](https://github.com/vbiard/demo-donnees), en
   interrogeant sa base PostgreSQL ; la requête SQL est affichée avec chaque
   réponse ;
2. sur des documents du café, avec les passages utilisés cités dans chaque
   réponse.

Le projet est en cours de construction. Il comprend pour l'instant le
serveur du modèle et l'assistant accessible depuis un navigateur.

## Serveur du modèle

Le modèle est servi par [vLLM](https://docs.vllm.ai), qui expose une API
compatible OpenAI. Le reste du projet passe par cette API : changer de modèle
ou de machine ne modifie que le fichier `.env`.

Deux configurations sont prévues :

| | Développement | Démonstration |
|---|---|---|
| Matériel | Portable, processeur 8 cœurs, 16 Go de RAM, sans GPU | GPU NVIDIA |
| Image vLLM | `vllm/vllm-openai-cpu` | `vllm/vllm-openai` |
| Modèle | [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B) | À choisir selon la mémoire du GPU |

La configuration de développement sert à vérifier le fonctionnement de
l'ensemble, pas la qualité des réponses.

## Assistant

L'assistant est [Open WebUI](https://github.com/open-webui/open-webui), une
interface de conversation open source, branchée sur le serveur du modèle.
Les comptes, les conversations et les réglages sont enregistrés sur la
machine. Les fonctions qui envoient des requêtes supplémentaires au modèle
pendant la saisie ou après chaque réponse (complétion automatique,
suggestions de questions, étiquettes) sont désactivées ; seul le titre de la
conversation est généré.

## Installation

Prérequis : Docker et Docker Compose. Pour la configuration GPU, le
[NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html).

```bash
cp .env.example .env
```

Dans `.env`, changez `VLLM_API_KEY` et `WEBUI_SECRET_KEY`, et décommentez
le bloc CPU ou le bloc GPU, puis :

```bash
docker compose up -d
```

Au premier démarrage, le modèle est téléchargé (environ 4,5 Go pour
Qwen3.5-2B) et conservé dans un volume Docker. Le serveur est prêt quand
`docker compose ps` indique `healthy`. Il répond sur
`http://localhost:8000/v1`, avec la clé de `VLLM_API_KEY`.

L'assistant démarre ensuite sur <http://localhost:3000>. Le premier compte
créé est le compte administrateur.

## Mesure des temps de réponse

```bash
python3 scripts/bench.py
```

Le script note le matériel, la version de vLLM et le modèle, puis mesure le
délai avant le premier mot de la réponse et la vitesse de génération, sur une
question courte et sur un texte d'environ 2 000 tokens. Les résultats
détaillés sont enregistrés dans `results/`.

Sur la configuration de développement (Intel Core Ultra 7 355, 8 cœurs,
16 Go de RAM, sans GPU), avec Qwen3.5-2B :

| Test | Tokens lus | Premier token | Génération |
|---|---:|---:|---:|
| Question courte | 63 | 0,7 s | 11,5 tokens/s |
| Texte long | 1 932 | 17,7 s | 11,2 tokens/s |

La toute première requête prend environ une minute, le temps de compiler les
noyaux de calcul. Il en va de même la première fois que le serveur traite
deux requêtes à la fois, par exemple une question et le titre de la
conversation dans l'assistant. Les noyaux sont conservés dans le volume
Docker : après un redémarrage, la première requête prend 1,4 s.

## Contact

Valentin Biard, ingénieur data ·
[valentinbiard.fr](https://valentinbiard.fr) ·
[Contact](https://valentinbiard.fr/contact) ·
[LinkedIn](https://fr.linkedin.com/in/valentin-biard)
