# Documentation technique

Comment installer, configurer, évaluer et mesurer la démo. Pour la présentation du
projet, voir le [README](../README.md).

## Prérequis

- [Docker](https://docs.docker.com/get-docker/) avec Docker Compose
- La base de la [démonstration Données](https://github.com/vbiard/demo-donnees),
  démarrée et chargée : voir son
  [guide de déploiement](https://github.com/vbiard/demo-donnees/blob/main/docs/deploiement.md)
  jusqu'au chargement des données (`docker compose up -d db`, puis
  `docker compose run --rm tools`). Appsmith n'est pas nécessaire.
- Pour l'évaluation et les tests : [uv](https://docs.astral.sh/uv/)
  (Python 3.15 est installé automatiquement par uv si besoin)
- Pour un GPU NVIDIA : le
  [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Lancer la démo

```bash
cp .env.example .env
```

Dans `.env` :

- remplacez les clés et les mots de passe `change-me…` par des valeurs
  générées, par exemple avec `openssl rand -hex 24` ;
- indiquez dans `CAFE_DB_ADMIN_PASSWORD` le `POSTGRES_PASSWORD` du `.env` de
  la démonstration Données ;
- décommentez le bloc CPU ou le bloc GPU (voir
  [Configurations](#configurations)).

Puis :

```bash
docker compose run --rm tools reader-setup   # rôle en lecture seule
docker compose up -d
docker compose run --rm tools webui-setup    # configuration d'Open WebUI
```

Au premier démarrage, le modèle est téléchargé (environ 4,5 Go pour
Qwen3.5-2B) et conservé dans un volume Docker. Le serveur du modèle est prêt
quand `docker compose ps` indique `healthy`. Il répond sur
`http://localhost:8000/v1` (API compatible OpenAI), avec la clé de
`VLLM_API_KEY`.

L'assistant démarre ensuite sur <http://localhost:3000>. `webui-setup`
attend qu'il réponde, puis :

1. crée le compte administrateur (`WEBUI_ADMIN_EMAIL`,
   `WEBUI_ADMIN_PASSWORD`), ou s'y connecte s'il existe déjà ;
2. enregistre les outils SQL comme serveur MCP ;
3. crée le modèle « Ventes du café » (voir [Agent SQL](#agent-sql)).

La commande peut être relancée : elle met la configuration à jour.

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

## Agent SQL

Le modèle « Ventes du café » d'Open WebUI répond aux questions sur les ventes
en interrogeant la base de la démonstration Données. Il utilise le modèle
servi par vLLM, avec :

- la consigne de [system_prompt.md](../src/demo_ia_locale/system_prompt.md) ;
- l'outil `run_sql` du serveur MCP `sql-tools`, dont la description contient
  le schéma de la base ([schema.md](../src/demo_ia_locale/schema.md)) ;
- l'appel d'outils natif de vLLM ; les outils intégrés d'Open WebUI
  (mémoire, notes, recherche dans les conversations…) sont désactivés pour
  ce modèle, pour laisser le contexte à la question et aux résultats.

Chaque appel de l'outil s'affiche sous la réponse : la requête SQL et le
résultat renvoyé par la base.

### Outils SQL

Le serveur [sql_tools.py](../src/demo_ia_locale/sql_tools.py) expose l'outil
`run_sql` en MCP (HTTP, `http://localhost:8001/mcp` depuis la machine), avec
la clé `SQL_TOOLS_API_KEY`. Tout client MCP peut l'utiliser, pas seulement
Open WebUI.

Les limites ne dépendent pas du modèle :

- **Rôle en lecture seule** : `cafe_reader` ne peut lire que les ventes, les
  référentiels, les lignes rejetées et les vues du tableau de bord
  ([db/reader.sql](../db/reader.sql)). Il n'a aucun droit d'écriture.
- **Une seule requête par appel**, exécutée dans une transaction en lecture
  seule. Une seconde instruction, par exemple après un point-virgule, est
  refusée.
- **Durée et volume** : une requête est annulée après 5 secondes, et au plus
  100 lignes sont renvoyées.

En cas d'erreur, l'outil renvoie le message de PostgreSQL : le modèle peut
corriger sa requête et réessayer.

Le rechargement des données de la démonstration Données recrée les tables,
ce qui retire les droits du rôle : relancez alors
`docker compose run --rm tools reader-setup`.

### Évaluation

```bash
uv run sql-eval
```

Pose douze questions dont la réponse est connue à l'agent, avec la même
consigne, les mêmes outils et le même modèle que dans Open WebUI, mais sans
passer par l'interface. Pour chaque question, une requête de référence
donne les valeurs attendues, qui doivent toutes figurer dans la réponse. Le
script affiche le résultat, la durée, le nombre de requêtes et d'erreurs
SQL de chaque question, et enregistre le détail dans `results/`.

### Tests

```bash
uv run pytest
```

Vérifie les limites des outils SQL (requêtes multiples, écritures, tables
non autorisées, durée, nombre de lignes) contre la base de la démonstration
Données, et la lecture des valeurs dans les réponses de l'agent.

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
