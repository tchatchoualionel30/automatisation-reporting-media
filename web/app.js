const state={version:'Lot initial',campaign:'Toutes',approved:false};
const euro=x=>x==null?'N/D':fmt(x,2)+' €';
function correct(){state.version='Lot corrigé';state.approved=false;state.campaign='Toutes';go(0)}
function approve(){if(state.version==='Lot corrigé'&&D.after.ok){state.approved=true;go(1)}}
function change(v){state.version=v;state.approved=false;state.campaign='Toutes';render()}
function draw(){
 const r=state.version==='Lot initial'?D.before:D.after,ok=r.ok,approved=state.approved&&ok;
 const y=r.admis.length,n=r.rejets.length;
 const full=r.controles.filter(x=>x.etat==='Complet').length;
 const duration=[['Réception des quatre exports','Opérations',8,2],['Normalisation et change','Analyste',15,2],['Contrôle des exceptions','Analyste',12,5],['Relecture et validation','Responsable média',10,5]];
 $('filters').innerHTML=select('version','Version du lot',['Lot initial','Lot corrigé']).replace("set('version',this.value)","change(this.value)")+(page===1?select('campaign','Campagne',['Toutes',...uniq(r.campagnes,'id')]):'')+'<div class="grow">'+tag('Empreinte '+r.empreinte.slice(0,12))+' '+btn('Recommencer',"change('Lot initial');go(0)")+'</div>';
 const status=notice(approved?'<b>Validation locale simulée.</b> Le rapport corrigé peut être téléchargé.':ok?'<b>Contrôles réussis.</b> Le responsable média doit encore approuver le lot.':'<b>Validation bloquée.</b> Corriger le libellé et le taux de change avant de rejouer.',approved?btn('Voir le rapport','go(1)','primary'):ok?btn('Simuler l’approbation','approve()','primary'):btn('Corriger et rejouer','correct()','primary'),!ok);
 if(page===0){
 $('view').innerHTML=kpis(['Lignes admissibles',y+' / '+(y+n),'Prévisualisation du lot'],['Rapports conformes',full+' / 4','Contrôle du manifeste'],['Anomalies bloquantes',n,pct(n,y+n)+' des lignes reçues'],['Mapping',r.version,ok?'Deux correctifs appliqués':'Référentiel initial'])+status+
 grid(box('Contrôle des plateformes','Les quatre fichiers sont obligatoires pour la validation.',table(['Plateforme','Attendues','Reçues','Admissibles','Contrôle'],r.controles.map(x=>[x.source,x.attendues,x.recues,x.conformes,tag(x.etat,x.etat==='Complet'?'ok':'alert')]))),box('Montants par devise','Contrôle en devise d’origine avant la conversion en euros.',table(['Devise','Source','Admis','En attente'],r.rapprochement.map(x=>[x.devise,fmt(x.brut,2),fmt(x.accepte,2),fmt(x.quarantaine,2)]))+'<div class="tools">'+btn('Examiner le rapport','go(1)')+'</div>'))+
 box(ok?'Corrections appliquées':'Lignes en quarantaine','Les lignes d’origine restent dans les fichiers de simulation.',table(['Plateforme','Ligne','Campagne','Anomalie','Correction'],D.before.rejets.map(x=>[x.source,x.ligne,x.campagne,x.motif,x.devise==='CHF'?'1 CHF vaut 1,06 € dans la simulation':'Associer à M00'])));
 }else if(page===1){
 let a=r.campagnes.filter(x=>state.campaign==='Toutes'||state.campaign===x.id);
 let detail=r.admis.filter(x=>state.campaign==='Toutes'||state.campaign===x.id);
 let max=Math.max(...a.map(x=>x.eur)),spend=sum(a,'eur'),clicks=sum(a,'clics');
 exported=approved?a:[];
 $('view').innerHTML=status+kpis(['Dépenses admissibles',euro(spend),approved?'Validées dans la simulation':'En prévisualisation'],['Impressions',fmt(sum(a,'impressions')),'Expositions simulées'],['Clics',fmt(clicks),'Sur les lignes retenues'],['Coût par clic',clicks?euro(spend/clicks):'N/D','Dépenses divisées par clics'],['Écart au budget',euro(sum(a,'ecart')),'Dépenses moins cible'])+
 grid(box('Dépenses par campagne','Montants convertis en euros.',a.slice().sort((x,y)=>y.eur-x.eur).map(x=>bar(x.id,x.eur,max,euro(x.eur))).join('')),box('Budget et coût par clic','Une seule cible par campagne pour le jour sélectionné.',table(['ID','Budget','Écart','CPC'],a.map(x=>[x.id,euro(x.budget),euro(x.ecart),euro(x.cpc)]))+(approved?'<div class="tools">'+btn('Télécharger le rapport',"download('rapport-v2',exported)",'primary')+'</div>':'')))+box('Audit des dépenses','La conversion est arrondie au centime par ligne.',table(['Source','Ligne','Libellé','ID','Coût','Devise','Taux','Euros'],detail.map(x=>[x.source,x.ligne,x.campagne,x.id,fmt(x.cout,2),x.devise,fmt(x.taux,4),euro(x.eur)])));
 }else if(page===2){
 $('view').innerHTML=notice('<b>Temps humain hypothétique sur le même lot.</b> Les durées sont des hypothèses de démonstration.')+
 grid(box('Étapes de travail','Responsabilités et minutes actives par lot.',table(['Étape','Responsable','Manuel','Assisté'],duration)),box('Charge humaine simulée','Le contrôle humain reste obligatoire.',bar('Manuel',45,45,'45 min','#755278')+bar('Assisté',14,45,'14 min')+'<div class="big">31 min</div><p>de différence théorique. Aucune durée client n’a été mesurée.</p>'))+box('Exécution sur poste local','Prototype ETL, pas RPA. La console rejoue deux états calculés par Python.','<ol><li>Contrôler le manifeste puis traiter les quatre sources.</li><li>Isoler les rejets et comparer les montants dans chaque devise.</li><li>Rejouer les corrections sous une nouvelle version.</li><li>Valider la bonne empreinte et écrire uniquement dans le dossier local.</li></ol>');
 }else{
 let h=D.history;
 $('view').innerHTML=kpis(['Lots complets',pct(sum(h,'complet'),h.length),sum(h,'complet')+' lots sur '+h.length],['Lots bloqués',h.length-sum(h,'complet'),'Avant correction'],['Lignes isolées',sum(h,'rejets'),'Les fichiers vides sont comptés à part'])+box('Historique initial sur six semaines','Le rejeu du lot du 29 novembre ne réécrit pas cet historique.',table(['Jour','Admissibles','Rejets','Statut','Incident'],h.slice().reverse().map(x=>[x.lot,x.admis,x.rejets,x.complet?tag('Complet','ok'):tag('Bloqué','alert'),x.incident||'—'])));
 }
}



