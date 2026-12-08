# Documentation technique

Comment installer, configurer et mesurer la démo. Pour la présentation du
projet, voir le [README](../README.md).

## Prérequis

- [Docker](https://docs.docker.com/get-docker/) avec Docker Compose
- Pour un GPU NVIDIA : le
  [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Lancer la démo

```bash
cp .env.example .env
```

Dans `.env`, changez `VLLM_API_KEY` et `WEBUI_SECRET_KEY`, et décommentez
le bloc CPU ou le bloc GPU (voir [Configurations](#configurations)), puis :

```bash
docker compose up -d
```

Au premier démarrage, le modèle est téléchargé (environ 4,5 Go pour
Qwen3.5-2B) et conservé dans un volume Docker. Le serveur du modèle est prêt
quand `docker compose ps` indique `healthy`. Il répond sur
`http://localhost:8000/v1` (API compatible OpenAI), avec la clé de
`VLLM_API_KEY`.

L'assistant démarre ensuite sur <http://localhost:3000>. Le premier compte
créé est le compte administrateur.

Par défaut, les conteneurs ne redémarrent pas seuls. Sur un serveur, ajoutez
`RESTART_POLICY=unless-stopped` dans `.env` pour qu'ils redémarrent après un
redémarrage de la machine ou un arrêt inattendu.

## Configurations

Le modèle est servi par [vLLM](https://docs.vllm.ai). Le matériel est choisi
par `COMPOSE_FILE` dans `.env`, qui ajoute à [compose.yaml](../compose.yaml)
l'un des deux fichiers suivants :

| | Processeur | GPU NVIDIA |
|---|---|---|
| Fichier | [compose.cpu.yaml](../compose.cpu.yaml) | [compose.gpu.yaml](../compose.gpu.yaml) |
| Image vLLM | `vllm/vllm-openai-cpu` | `vllm/vllm-openai` |
| Usage | Vérifier le fonctionnement de l'ensemble avec un petit modèle | Démonstration |

Le modèle, la longueur de contexte et les options de vLLM se règlent aussi
dans `.env` : changer de modèle ou de machine ne modifie que ce fichier.

Sur processeur, vLLM est lancé avec `--enforce-eager` : avec la compilation,
son démarrage se bloque pendant la préparation des noyaux de l'attention
linéaire des modèles Qwen3.5.

## Assistant

Open WebUI utilise le serveur du modèle par son API compatible OpenAI. Ses
réglages sont dans [compose.yaml](../compose.yaml) :

- interface en français, avec le modèle servi par vLLM sélectionné par
  défaut ;
- fonctions qui envoient des requêtes supplémentaires au modèle pendant la
  saisie ou après chaque réponse désactivées (complétion automatique,
  suggestions de questions, étiquettes) ; seul le titre de la conversation
  est généré ;
- aucun appel à des services extérieurs : ni vérification des mises à jour,
  ni partage communautaire, ni statistiques d'utilisation.

Les comptes, les conversations et les réglages sont enregistrés dans le
volume Docker `open-webui`.

## Mesure des temps de réponse

```bash
python3 scripts/bench.py
```

Le script n'a besoin que de Python 3.10 ou plus récent. Il note le
matériel, la version de vLLM et le modèle, puis mesure le délai avant le
premier token et la vitesse de génération, sur une question courte et sur
un texte d'environ 2 000 tokens. Chaque mesure est la médiane de plusieurs
essais (`--runs`, 3 par défaut). Les résultats détaillés sont enregistrés
dans `results/`.

La toute première requête prend environ une minute sur processeur, le temps
de compiler les noyaux de calcul. Il en va de même la première fois que le
serveur traite plusieurs requêtes à la fois, par exemple une question et le
titre de la conversation dans l'assistant. Les noyaux sont conservés dans le
volume Docker : après un redémarrage, la première requête est immédiate.
