# Procédure d'usage en crise
Version de travail

 
 
Comment utiliser le réseau MeshCore en Bretagne lorsque les réseaux opérateurs sont indisponibles : plan de canaux, équipement des porteurs et discipline de trafic.

 

 LoRa 869,618 MHz
 Bretagne : 22, 29, 35, 56, 44
 20 octobre 2026
 Collectif PMRS
 

 

 Imprimer
 

 

 
 

 
01Objet et périmètre

 

 

 
Ce que le réseau permet

 
L'échange de messages texte courts entre porteurs équipés, sans opérateur, sans Internet et sans alimentation secteur, dans la limite de la couverture des répéteurs.

 

 

 
Ce qu'il ne permet pas

 
Ni la voix (elle passe par le PMR446 et la CB), ni l'image, ni les fichiers. Il ne joint que des porteurs déjà équipés et configurés : on ne rejoint pas le réseau pendant la crise.

 

 

 

 Il ne remplace aucun moyen officiel
 
Les appels d'urgence passent par le 18, le 15 et le 112 tant qu'un réseau les porte. Le PMRS est un moyen de repli entre porteurs identifiés, pas un canal d'alerte du public ni un accès aux secours. Aucun message reçu sur le réseau ne vaut engagement de moyens de secours.

 

 

 Articulation avec la phonie
 
Cette procédure couvre le maillage LoRa MeshCore. Elle s'utilise avec la veille phonie du PMRS : PMR446 (canal 7 urgences et secours, canal 8 appel) pour les échanges de proximité et CB (canal 9 urgences et secours, canal 27 appel) pour les liaisons de voix à plus longue portée. Une information reçue en phonie et qui doit aller loin, ou garder une trace écrite, est retransmise sur le maillage.

 

 
Qui l'applique. Les porteurs de terminaux listés au chapitre 4, après remise de leurs clés de canaux et vérification de leur matériel.

 

 
Architecture d'emploi

 

 
TerminauxSmartphone + compagnon, T-Deck, ThinkNode M9

 
R1Point haut solaire

 
R2Point haut solaire

 
TerminauxSecteur voisin, département limitrophe

 

 
Portée terminal → répéteur : de quelques centaines de mètres à quelques kilomètres selon l'antenne et le relief. Un terminal hors de portée de tout répéteur est isolé, même si le reste du réseau fonctionne.

 

 

 
 

 
02Principes d'emploi

 
Un message direct est acquitté, un message de canal ne l'est pas. Cette différence commande tout l'emploi du réseau.

 

 

 
Message direct

 
Acquitté, route mémorisée

 
Le premier message vers un correspondant se propage en diffusion ; à l'arrivée, son terminal renvoie un accusé qui fixe la route, et les messages suivants l'empruntent directement. En cas de rupture, MeshCore réessaie trois fois puis repart en diffusion pour reconstruire un chemin.

 
→ Toute demande qui engage une action passe par là.

 

 

 
Message de canal

 
Diffusé à tout le maillage, aucun accusé

 
Pas de destinataire unique, donc pas de route apprise et pas d'accusé de réception. Un message de canal part sans garantie de lecture, et l'identité de l'émetteur n'est pas garantie.

 
→ Situation générale seulement, jamais un ordre.

 

 

 
Ce qui en découle

 
 
Toute demande qui engage une action se fait en message direct, nommément à son destinataire, pour disposer de l'accusé.

 
Les canaux servent à la situation générale et aux appels non nominatifs. Un silence sur un canal ne signifie rien.

 
Une information engageante reçue par canal se recoupe en direct avant d'être exploitée.

 

 
Discipline de trafic

 
La bande 869,4–869,65 MHz est limitée à 10 % de rapport cyclique : un émetteur ne peut occuper la fréquence plus de 6 minutes par heure. Le débit utile est de l'ordre de la phrase, pas du paragraphe.

 

 

Court

Une information par message, pas de politesse ni de signature : le nom du terminal identifie déjà l'émetteur.

 

Patient

Pas de répétition avant 10 minutes. Un message non acquitté n'est pas perdu : il peut être en cours de reroutage.

 

Silencieux

Pas d'accusé de courtoisie sur les canaux : chaque message de groupe consomme du temps d'antenne pour tout le monde.

 

Discret

Partage de position à la demande, jamais en automatique périodique.

 

 

 
 

 
03Plan de canaux préétabli

 
Les canaux se créent à froid, jamais pendant la crise : un canal privé suppose la distribution préalable d'un secret de 32 octets à chaque porteur.

 
La conduite opérationnelle se fait par département : chaque canal opérations reste limité à sa région départementale, ce qui évite de saturer la bande sur toute la Bretagne. Les responsables départementaux se coordonnent sur un canal régional dédié.

 

 

Public

Présent sur tous les terminaux.

 

Hashtag

Clé dérivée du nom : quiconque connaît le nom y entre. Pas confidentiel.

 

Privé

Secret aléatoire de 32 octets partagé hors réseau, par QR code en main propre ou messagerie chiffrée.

 

 

 
 
CanalTypeRégionUsagePorteurs

 
 
PublicpublicfrVeille générale, prise de contactTous

 
#bretagnehashtagfr-breSituation régionale, information non sensibleTous les porteurs bretons

 
#finistere
#cotes-darmor
#morbihan
#ille-et-vilaine
#loire-atlantiquehashtagfr-29
fr-22
fr-56
fr-35
fr-44Situation départementale, information non sensiblePorteurs du département

 
pmrs-29-operations
… un par départementprivéfr-29…Conduite opérationnelle dans le départementPorteurs engagés du département

 
pmrs-bzh-coordinationprivéfr-breCoordination quand un événement touche plusieurs départementsResponsables départementaux

 
pmrs-bzh-techniqueprivéfr-breÉtat des répéteurs, pannes, interventionsÉquipe technique

 
#testhashtagfr-breEssais et exercices, hors activationTous

 
 
 

 

 Rien de sensible sur Public ni sur un hashtag
 
Ces canaux sont lus par les répéteurs, les nœuds observateurs et les passerelles Internet de la communauté. Coordonnées de personnes, états de santé et informations nominatives ne passent que par canal privé ou message direct.

 

 
Conventions de nommage

 
La communauté française a fixé des règles qu'il faut suivre pour rester interopérable.

 
 
HashtagsMinuscules non accentuées, chiffres et tirets uniquement. Pas d'espace, pas de caractère spécial.

 
TerminauxNuméro de département, 4 à 6 lettres de commune, puis texte libre — 29QUIM Mairie. Rester sous 22 caractères : au-delà, le nom Bluetooth des compagnons pose problème.

 
Régionseu, fr, fr-bre et la région du département (fr-22, fr-29, fr-35, fr-56, fr-44) sur les répéteurs, avec fr par défaut. La région limite la zone de retransmission d'un canal et évite d'inonder le réseau national avec du trafic local.

 
 

 À trancher
 
Les noms de canaux ci-dessus sont une proposition. À vérifier avec la communauté bretonne (canaux hashtag déjà en usage, rattachement de la Loire-Atlantique à fr-bre) et à valider avec les partenaires, en particulier si un canal doit être partagé avec une ADRASEC ou une réserve communale, qui ont leurs propres conventions.

 

 

 
 

 
04Parc de terminaux

 
Deux familles : le compagnon piloté par smartphone, et le terminal autonome à clavier. Les deux doivent coexister — le smartphone tombe en panne de batterie avant la radio.

 

 
 
TerminalSaisieAutonomie annoncéeAtoutsLimites

 
 
Compagnon + smartphoneClavier du téléphone, liaison BLECompagnon : plusieurs jours. Téléphone : le maillon faibleSaisie rapide, carte, coût faible, application officielleDépend d'un téléphone chargé ; deux appareils ; appairage BLE à refaire après redémarrage

 
LilyGo T-Deck PlusClavier physique, trackball1 à 2 j GPS actif ; 3 à 4 j GPS coupé (2000 mAh)Autonome ; cartes hors ligne sur microSD ; antenne externe possibleClavier exigu ; autonomie faible écran allumé ; fonctions avancées derrière un enregistrement payant

 
Elecrow ThinkNode M9Clavier QWERTY 37 touches, écran 2,4″4 à 5 j en veille selon le constructeur (2300 mAh)Autonome ; GPS multiconstellation et boussole ; messages et canaux d'embléePortée mesurée ~450 m en zone bâtie, ~1 km dégagé ; coque arrière collée ; fonctions derrière un déblocage payant

 
 
 

 
Ce que cela impose à la dotation

 
 
Un terminal autonome par point de commandement. Le T-Deck ou le M9 fonctionne sans smartphone : c'est le matériel à placer en mairie, au PC de secours ou dans un véhicule.

 
Un compagnon + smartphone pour les porteurs mobiles. Plus léger, plus rapide à saisir, à condition d'avoir une batterie externe.

 
La portée du M9 est celle d'un terminal, pas d'un répéteur. Avec son antenne interne, il doit être à portée d'un répéteur : il ne couvre pas un secteur par lui-même.

 
Un moyen de recharge autonome pour chaque terminal : batterie externe chargée ou panneau pliant, vérifié au contrôle périodique.

 
 

 
 

 
05Préparation à froid

 
Tout se joue avant la crise : un terminal non préparé est inutilisable le jour venu, et un canal privé ne se distribue pas par radio.

 

 
Conditionnement d'un terminal, à la remise au porteur

 
 

 
 
Firmware MeshCore à jour, rôle Companion (jamais Repeater sur un terminal mobile)

 
Profil radio France : 869,618 MHz, BW 62,5 kHz, SF8, CR8, région par défaut fr

 
Nom du terminal à la convention : DDXXXX Nom (DD : numéro de département), moins de 22 caractères

 
Canaux Public, #bretagne, hashtag de son département et #test ajoutés

 
Canaux privés chargés par QR code, en main propre, selon le rôle du porteur

 
Contacts des correspondants habituels échangés et testés en message direct

 
Partage de position automatique désactivé

 
Batterie chargée à 100 %, moyen de recharge autonome fourni

 
Test réel : un message direct acquitté et un message de canal, depuis le lieu d'emploi prévu

 
Fiche d'une page remise au porteur : gabarits de messages et numéros utiles

 
 
Tout décocher Les cases cochées restent mémorisées dans ce navigateur uniquement.

 
Distribution des clés de canaux privés

 
Le secret d'un canal privé fait 32 octets, soit 64 caractères hexadécimaux dans l'URI de partage. Il se transmet par QR code en main propre, ou à défaut par messagerie chiffrée. Jamais par SMS, jamais par courriel en clair, jamais sur le réseau lui-même.

 
Tenir un registre des porteurs par canal. Un canal privé ne se révoque pas individuellement : retirer un accès suppose de générer un nouveau secret et de le rediffuser à tous les autres.

 
Contrôle périodique

 

 
 
PériodicitéActionResponsable

 
 
MensuelleAppel de tous les porteurs sur #test : chacun répond, les absents sont relancésAnimateur réseau

 
MensuelleRelève de l'état des répéteurs : batterie, dernière annonce reçueÉquipe technique

 
TrimestrielleExercice : un message traverse la région de bout en bout (par exemple de Brest à Rennes), délai mesuréAnimateur réseau

 
SemestrielleVérification des terminaux dormants : charge, firmware, canaux validesPorteur

 
AnnuelleRevue du plan de canaux et du registre des porteursResponsable départemental

 
 
 

 
Un terminal rangé dans un tiroir pendant six mois est un terminal déchargé : le contrôle semestriel n'est pas optionnel.

 

 
 

 
06Conduite en crise

 
Le réseau passe par cinq états. Le passage d'un état au suivant est prononcé, pour son département, par le responsable départemental, ou à défaut par le premier porteur qui constate la situation. Quand un événement touche plusieurs départements, les responsables départementaux se coordonnent sur pmrs-bzh-coordination.

 
 
VeillePermanentTerminal chargé et joignable ; aucune obligation d'écoutePublic

 
Pré-alerteVigilance orange ou rougeCharger le terminal, l'emporter, confirmer sa disponibilité en direct#bretagne, hashtag départemental

 
ActivationCoupure constatée ou demande partenaireAllumer, annoncer position et état en un message, puis écouterpmrs-XX-operations

 
ConduitePendant l'événementPoint de situation à cadence fixée ; demandes en message directpmrs-XX-operations

 
LevéeRéseaux opérateurs rétablisMessage de fin, recharge, compte rendu sous 48 hhashtag départemental

 

 

 

 
À l'activation

 
 
Annoncer. Un message sur le canal opérations de son département : indicatif, commune, état du porteur, moyen disponible. Un seul message.

 
Établir le contact nominatif. Un message direct vers le responsable départemental de son secteur, pour obtenir l'accusé et fixer la route.

 
Se taire. Pas de trafic de confirmation sur les canaux. L'écoute est la posture par défaut.

 
 

 

 
Cadence des points de situation

 
Un point par heure et par porteur au maximum, aux heures rondes, décalé de 5 minutes par porteur pour éviter les collisions.

 
Un porteur sans changement ne transmet rien : l'absence de message vaut « situation inchangée ». Hors cadence, on n'émet que pour un fait nouveau ou une demande.

 

 

 

 
Priorités quand le trafic sature

 
 
Atteinte à des personnes : secours requis, personne isolée, bâtiment évacué

 
Demande de moyen émanant d'un partenaire institutionnel

 
État du réseau : répéteur tombé, secteur injoignable

 
Situation générale

 
Logistique interne

 
 

 

 À trancher avec les partenaires
 
Qui prononce l'activation, et selon quel seuil ? Tant que ce point n'est pas arrêté, département par département, avec le SIDPC, le SDIS ou la commune concernée, le réseau reste un moyen interne au collectif et ne peut pas être annoncé comme un appui à la chaîne de secours.

 

 

 
 

 
07Gabarits de messages

 
Un format fixe se lit vite sur un écran de 2,4 pouces et se saisit sans réfléchir. Champs séparés par des barres verticales, sans accent, mot-clé de tête en majuscules.

 
 
Prise de posteDISPO|commune|moyenDISPO|Quimper|vehiculeCopier

 
Point de situationSITU|commune|fait|evolutionSITU|Carhaix|routes coupees nord|stableCopier

 
DemandeDEM|quoi|ou|pour quandDEM|groupe electrogene|mairie Pontivy|avant 18hCopier

 
Information urgenteURG|quoi|ouURG|personne isolee|12 rue des Ecoles LannionCopier

 
Accusé avec suiteRECU|reference|suite donneeRECU|DEM Pontivy|transmis mairieCopier

 
État réseauRES|repeteur|etatRES|29QUIM-toit|muet depuis 14hCopier

 
FinFIN|commune|retour normalFIN|Carhaix|reseau operateur retabliCopier

 

 

 

 
Règles de rédaction

 
 
Pas d'accent ni de caractère spécial : certains afficheurs les rendent mal et ils coûtent des octets.

 
Une information par message. Deux faits distincts font deux messages.

 
Jamais de donnée nominative ni d'état de santé sur un canal public ou hashtag. Un URG qui désigne une personne part en message direct ou sur le canal privé opérations.

 
Heures en format 24 h : 18h, 0730.

 
Pas de signature : le nom du terminal identifie l'émetteur.

 
 

 

 Ce qu'on ne transmet pas
 
Ni coordonnées personnelles, ni état de santé nominatif, ni information susceptible de déclencher un déplacement de secours sans passer par le 18 ou le 112.

 
Si une situation relève des secours et qu'un moyen téléphonique existe quelque part sur le secteur, c'est ce moyen qui est utilisé ; le réseau sert à faire remonter l'information jusqu'à un point où ce moyen existe.

 

 

 

 
 

 
08Limites et points à trancher

 
La procédure est utilisable en interne dès maintenant. Elle ne peut pas être présentée comme un dispositif opérationnel tant que les points suivants ne sont pas réglés.

 

 

 
Limites techniques assumées

 
 
Pas d'accusé sur les canaux. Un message de groupe part sans confirmation de lecture.

 
Pas d'authentification de l'émetteur sur un canal. Un membre du canal peut faire apparaître un message sous une autre identité : les canaux ne portent donc pas d'ordre.

 
Débit très faible. 10 % de rapport cyclique maximum, messages texte courts uniquement.

 
Couverture discontinue. Un secteur desservi par un seul répéteur n'a pas de route de secours.

 
Terminaux à portée réduite. Le M9 et le T-Deck sur antenne interne restent des terminaux de proximité, pas des relais.

 
 

 

 
À arrêter avec les partenaires

 
 
Qui prononce l'activation, et sur quel seuil.

 
Articulation avec les ADRASEC départementales, qui disposent d'un agrément de sécurité civile et sont activées par le préfet via le SIDPC — le PMRS n'a pas ce statut.

 
Qui détient un terminal côté institutionnel, et qui en assure la charge.

 
Ce que l'institution accepte de voir transiter sur un réseau bénévole non conventionné.

 
 

 

 

 Rappel de statut
 
Le PMRS est une initiative citoyenne. Il n'est pas directement intégré à la chaîne ORSEC.

 

 

 
 

 
—Sources

 
 
MeshCore — Channels (wiki communautaire) — types de canaux. wiki.meshcore.kiwi

 
EastMesh — Channels and keys — secret de 32 octets, URI de partage, chiffrement. wiki.eastmesh.au

 
Gaulix — Règles de base MeshCore — nommage, canaux, régions. gaulix.fr

 
MeshCore France — profil radio 869,618 MHz / 62,5 kHz / SF8 / CR8. meshcore.fr

 
NodakMesh — How MeshCore works — rôles, accusés, reroutage. nodakmesh.org

 
LocalMesh — MeshCore T-Deck guide — autonomie T-Deck Plus. localmesh.nl

 
CNX Software — ThinkNode M9 review — caractéristiques, portée mesurée, limites. cnx-software.com

 
Décision Arcep n° 2014-1263 modifiée — 869,4–869,65 MHz, 500 mW PAR, 10 %. arcep.fr
