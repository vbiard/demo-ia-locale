# IA locale : questions sur les ventes et recherche dans des documents

[![vLLM](https://img.shields.io/badge/vLLM-30A2FF?logo=vllm&logoColor=white)](https://docs.vllm.ai)
[![Qwen](https://img.shields.io/badge/Qwen3.5-615CED?logo=qwen&logoColor=white)](https://huggingface.co/Qwen)
[![Open WebUI](https://img.shields.io/badge/Open%20WebUI-000000)](https://github.com/open-webui/open-webui)
[![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)](https://www.docker.com)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow)](LICENSE)

Démonstration de la prestation
[IA locale](https://valentinbiard.fr/prestations#%F0%9F%A4%96-ia-locale),
présentée sur [valentinbiard.fr](https://valentinbiard.fr/demonstrations/ia-locale).
Ce dépôt contient quatre parties, dont la dernière est en préparation :

1. un modèle de langage open source, installé en local et servi par vLLM ;
2. un assistant accessible depuis un navigateur, construit avec Open WebUI ;
3. des réponses en français sur les ventes de la
   [démonstration Données](https://github.com/vbiard/demo-donnees), obtenues
   en interrogeant sa base de données, avec la requête SQL affichée dans
   chaque réponse ;
4. la recherche dans des documents de l'entreprise, avec les passages
   utilisés cités dans chaque réponse.

## Assistant

L'assistant s'utilise depuis un navigateur, comme les assistants en ligne
les plus courants : on pose une question en français et la réponse
s'affiche au fur et à mesure. Chaque utilisateur a son compte et retrouve
ses conversations.

Le modèle de langage fonctionne en local : les questions, les réponses et
les documents restent sur la machine. L'assistant est
[Open WebUI](https://github.com/open-webui/open-webui), une interface open
source largement utilisée. Le modèle peut être remplacé par un modèle plus
récent ou plus grand sans changer l'assistant.

## Questions sur les ventes

L'assistant répond aux questions sur les ventes, par exemple
« Quel article rapporte le plus ? » ou « Combien de cafés ont été vendus à
emporter ? ». Pour chaque question, le modèle écrit une requête SQL,
l'exécute sur la base de données et rédige sa réponse à partir du résultat.
Sous chaque réponse, la requête et le résultat renvoyé par la base sont
affichés : chaque chiffre peut être vérifié. Si la base refuse une requête,
le modèle lit le message d'erreur, corrige sa requête et réessaie.

![Question sur les ventes dans l'assistant, avec la requête SQL et le résultat de la base](docs/images/questions-ventes.png)

Le modèle passe par un accès en lecture seule, limité aux ventes et aux
tableaux de bord : il ne peut ni modifier ni supprimer de données, ni lire
le reste de la base. Ces limites sont appliquées par la base de données et
par le serveur d'outils, et non par les consignes données au modèle. Cet
accès suit le protocole MCP, le standard ouvert de connexion des modèles de
langage aux outils : il peut servir à d'autres agents que l'assistant.

Les ventes sont celles de la démonstration Données : 9 064 ventes de 2023,
issues du jeu de données public
[Cafe Sales - Dirty Data for Cleaning Training](https://www.kaggle.com/datasets/ahmedmohamed2003/cafe-sales-dirty-data-for-cleaning-training)
(Kaggle), publié par Ahmed Mohamed sous licence
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Ce dépôt ne
contient pas les données : l'assistant interroge la base de la
démonstration Données. Les captures d'écran, qui en montrent des extraits,
sont sous la même licence ; le code est sous licence [MIT](LICENSE).

## Recherche dans des documents

Cette partie reste à réaliser. L'assistant répondra aussi à des questions
sur des documents de l'entreprise, rédigés pour la démonstration, et citera
dans chaque réponse les passages utilisés.

## Contenu du dépôt

Pour installer ou modifier la démo :

| Élément | Contenu |
|---|---|
| [Documentation technique](docs/technique.md) | Installation, configuration, évaluation et mesure des temps de réponse |
| [Services Docker](compose.yaml) | Serveur du modèle, assistant et outils SQL |
| [Outils SQL](src/demo_ia_locale/sql_tools.py) | Accès en lecture seule à la base, pour l'agent |
| [Droits de l'agent](db/reader.sql) | Tables et vues que l'agent peut lire |
| [Consigne de l'agent](src/demo_ia_locale/system_prompt.md) | Instructions données au modèle pour les questions sur les ventes |
| [Configuration](.env.example) | Modèle, matériel (processeur ou GPU NVIDIA) et clés d'accès |
| [Évaluation](src/demo_ia_locale/evaluate.py) | Douze questions dont la réponse est connue |
| [Mesure des temps de réponse](scripts/bench.py) | Délai avant la réponse et vitesse de génération |

## Contact

Valentin Biard, ingénieur data ·
[valentinbiard.fr](https://valentinbiard.fr) ·
[Contact](https://valentinbiard.fr/contact) ·
[LinkedIn](https://fr.linkedin.com/in/valentin-biard)
