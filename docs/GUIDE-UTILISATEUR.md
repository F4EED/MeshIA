# MeshIA, mode d’emploi

Guide tout simple, pour les débutants de 7 à 90 ans.  
**Version du document :** 1.44 — 29 décembre 2026 (Europe/Paris)  
Version illustrée, plus agréable à lire : [GUIDE-UTILISATEUR.html](GUIDE-UTILISATEUR.html)  
Version à imprimer : [GUIDE-UTILISATEUR.pdf](GUIDE-UTILISATEUR.pdf)

## C’est quoi, MeshIA ?

MeshIA est une petite boîte. Dedans, il y a un Raspberry Pi, comme un mini-ordinateur, et une radio.

On peut lui poser une question. Elle cherche la réponse dans ses fiches, puis elle répond.

Elle marche même quand Internet est coupé. Il suffit d’être près d’elle, ou d’avoir une radio qui peut lui parler.

Deux façons de s’en servir :

1. Sur un téléphone ou un ordinateur, avec une page web.
2. Avec une radio MeshCore, en message privé.

## D’abord, la sécurité

**MeshIA n’est pas un médecin, ni un pompier.** Ses fiches sont des aide-mémoire. Elles peuvent être incomplètes.

En cas d’urgence, appelle tout de suite :

- **15** pour le SAMU
- **18** pour les pompiers
- **112** pour les urgences en Europe
- **114** par SMS

## Je pose une question sur l’écran

1. Allume le téléphone ou l’ordinateur.
2. Ouvre la liste des Wi-Fi. Choisis le réseau **MeshIAWifi**. Le mot de passe est écrit dans le fichier **password.md**, sur la carte ou à côté de la boîte.
3. Ouvre le navigateur. Tape cette adresse : **http://192.168.4.1/meshia**  
   Si la boîte est branchée à la box avec un câble, on peut aussi essayer : **http://192.168.1.61/meshia**
4. La page Connexion s’affiche. Écris l’identifiant et le mot de passe. Ils sont aussi dans **password.md**. Puis appuie sur **Entrer**.

![Page de connexion](captures/portail-connexion.png)

5. Tu arrives sur la page Recherche. Écris un mot, par exemple **eau** ou **etouffement**. Appuie sur **Chercher**.

![Page de recherche](captures/portail-recherche.png)

![Résultat etouffement](captures/portail-recherche-etouffement.png)

Le Wi-Fi **MeshIAWifi** ne donne pas Internet. C’est normal. Pour retrouver Internet, reconnecte-toi à ton Wi-Fi habituel.

## Je pose une question avec la radio

Il faut une radio MeshCore : un M9, un T-Deck, un T-Lora Pager, ou un téléphone relié à une radio MeshCore.

1. Vérifie que ta radio parle comme MeshIA : mode **EU/UK Narrow**, et région **fr-42**. Si tu ne sais pas où cliquer, demande à la personne qui a réglé ta radio.
2. Cherche les voisins, avec Discover ou Scan. Le nom à trouver est **FR42-Meshia**. Il n’y a pas de tiret entre FR et 42.
3. Ajoute ce nom dans tes contacts.
4. Ouvre la conversation **privée** de FR42-Meshia. N’écris pas dans le salon Public : MeshIA ne lit pas ce salon.
5. Écris ta question, par exemple **aide** ou **eau**. Envoie.
6. La première fois, MeshIA répond : **Inscription en attente.** C’est normal. Un adulte responsable doit t’autoriser sur la page Nœuds. Ensuite, tu peux reposer ta question.

![Page Nœuds](captures/portail-noeuds.png)

Si tu es loin, la réponse peut passer par d’autres radios, appelées répéteurs. Dans la conversation de FR42-Meshia, ouvre le menu Chemin, puis Flood / reset. Ensuite, renvoie la question.

## Des questions qui marchent

| Tu écris | MeshIA comprend |
|---|---|
| **aide** | la liste des sujets |
| **eau** | comment rendre l’eau potable |
| **kit72h** | le sac prêt pour 72 heures |
| **radio** | comment parler à MeshIA |
| **urgence** | les numéros à appeler |

Tu peux écrire sans accents. **etouffement** marche aussi bien que **étouffement**.

La réponse arrive parfois en plusieurs petits messages. Attends quelques secondes entre chaque message.

## Si ça ne marche pas

**La page ne s’ouvre pas**

- Vérifie que tu es bien sur le Wi-Fi **MeshIAWifi**.
- Retape l’adresse à la main : **http://192.168.4.1/meshia**
- Attends une minute après avoir allumé la boîte.

**Le mot de passe est refusé**

- Regarde **password.md**. Il y a un mot de passe pour le Wi-Fi, et un autre pour la page.

**La radio ne répond pas**

- Vérifie le nom : **FR42-Meshia**.
- Vérifie que c’est un message privé, pas Public.
- Rapproche-toi de la boîte.
- Si c’est ta première question, attends l’autorisation.

## Pour la personne qui s’occupe de la boîte

Si tu es administrateur, tu vois des boutons en plus : Nœuds, Statistiques, Utilisateurs, Administration.

- **Nœuds** : dire oui ou non à une radio qui veut poser des questions.
- **Utilisateurs** : créer un compte, changer un mot de passe.
- **Administration** : faire connaître la radio de MeshIA, et mettre la boîte à l’heure.

![Page Administration](captures/portail-administration.png)

Les notices plus techniques restent dans le [README](../README.md) et dans [raspberry/CONFIGURATION.md](../raspberry/CONFIGURATION.md).
