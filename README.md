# Veille studios — animation 3D

## Mise en route (10 min)
1. Créer un dépôt GitHub **privé ou public** et y envoyer tous ces fichiers.
2. Sur ton téléphone, installer l'app **ntfy** et t'abonner à un sujet secret (ex. `veille-iso-x7k29`).
3. Dépôt > Settings > Secrets > Actions : ajouter `NTFY_TOPIC` = le nom du sujet.
   (Option Telegram : `TELEGRAM_TOKEN` et `TELEGRAM_CHAT`.)
4. Dépôt > Settings > Pages : publier la branche `main` (racine) pour voir le tableau de bord.
5. Onglet Actions : lancer « veille » une fois à la main. Le 1er passage mémorise les offres existantes sans notifier.

## Ajouter un studio (studios.json)
- Page carrière sur SmartRecruiters / Greenhouse / Lever : `"type"` + `"id"` (le nom dans l'URL), `"enabled": true`.
- Autre site : `"type": "html"` + `"url"` de la page des offres (pages statiques seulement).

## Activer d'autres studios
`python detect.py <page carrières>` repère le système de recrutement et affiche la ligne à coller dans `studios.json`.
Systèmes pris en charge : Lever, Greenhouse, SmartRecruiters, Recruitee, Workable, pages HTML statiques.
Dayforce (Eidos) et les sites maison (Ubisoft) demandent un adaptateur supplémentaire.
