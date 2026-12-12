import urllib.error
import urllib.request
from pathlib import Path

PROTOCOLS_DIR = Path(__file__).parent.parent / "data" / "protocols"

SOURCES = [
    {"file": "has_fausses_routes_2026.pdf", "year": 2026,
     "title": "HAS – Flash sécurité patient : fausses routes",
     "url": "https://has-sante.fr/upload/docs/application/pdf/2026-02/dir1/fsp_fausses_routes_-_lorsquune_petite_boulette_devient_un_tres_gros_pepin.pdf",
     "lang": "fr"},
    {"file": "has_chutes_synthese_2024.pdf", "year": 2024,
     "title": "HAS – Personnes âgées à risque de chute (synthèse)",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2024-04/synthese_aps_personnes_agees_a_risque_de_chute.pdf",
     "lang": "fr"},
    {"file": "has_saed_2019.pdf", "year": 2019,
     "title": "HAS – Outil Saed : structurer la communication entre professionnels",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2019-02/outil_14_outil__saed_.pdf",
     "lang": "fr"},
    {"file": "has_denutrition_fiche_2021.pdf", "year": 2021,
     "title": "HAS – Diagnostic de la dénutrition (fiche outil)",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2022-05/reco368_fiche_outil_denutrition_pa_cd_20211110_v1.pdf",
     "lang": "fr"},
    {"file": "inrs_precautions_standard_2017.pdf", "year": 2017,
     "title": "INRS – Les précautions standard (synthèse des recommandations SF2H 2017)",
     "url": "https://www.inrs.fr/dam/inrs/CataloguePapier/DMT/TI-TM-42.pdf",
     "lang": "fr"},
    {"file": "has_transcription_prescriptions_2026.pdf", "year": 2026,
     "title": "HAS – Flash sécurité patient : (re)transcription des prescriptions",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2026-02/dir1/flash_securite_patient__retranscription_des_prescriptions_medicamenteuses._copier_une_prescription_cest_risquer_de_coller_de.pdf",
     "lang": "fr"},
    {"file": "has_neuroleptiques_2022.pdf", "year": 2022,
     "title": "HAS – Flash sécurité patient : patient sous neuroleptique",
     "url": "https://has-sante.fr/upload/docs/application/pdf/2022-10/flash_securite_patient_-_patient_sous_neuroleptique_la_vigilance_est_la_bonne_pratique.pdf",
     "lang": "fr"},
    {"file": "has_violence_plan_prevention_2016.pdf", "year": 2016,
     "title": "HAS – Plan de prévention partagé (outil 03)",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2016-10/outil_03_plan_prevention.pdf",
     "lang": "fr"},
    {"file": "has_isolement_synthese_2017.pdf", "year": 2017,
     "title": "HAS – Isolement en psychiatrie générale (synthèse)",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2017-08/isolement_synthese_v3.pdf",
     "lang": "fr"},
    {"file": "has_contention_synthese_2017.pdf", "year": 2017,
     "title": "HAS – Contention mécanique en psychiatrie générale (synthèse)",
     "url": "https://has-sante.fr/upload/docs/application/pdf/2017-08/contention_synthese_v3_actualisee.pdf",
     "lang": "fr"},
    {"file": "has_benzodiazepines_insomnie_2024.pdf", "year": 2024,
     "title": "HAS – Quelle place pour les benzodiazépines dans l'insomnie ? (fiche)",
     "url": "https://www.has-sante.fr/upload/docs/application/pdf/2024-07/bum_bzd_insomnie_11_07_24_vf.pdf",
     "lang": "fr"},
    {"file": "has_crise_suicidaire_2000.pdf", "year": 2000,
     "title": "HAS (ANAES) – La crise suicidaire : reconnaître et prendre en charge (texte court)",
     "url": "https://has-sante.fr/upload/docs/application/pdf/suicicourt.pdf",
     "lang": "fr"},
    {"file": "ervma_deshydratation_2023.pdf", "year": 2023,
     "title": "ERVMA (CHU de Tours) – La déshydratation en EHPAD (fiche pratique)",
     "url": "https://chu-tours.fr/vieillissement/wp-content/uploads/sites/11/2024/05/ERVMA-2023-fiche-pratique-la-deshydratation.pdf",
     "lang": "fr"},
    {"file": "hug_escarres_2017.pdf", "year": 2017,
     "title": "HUG – Escarres : évaluation du risque, prévention et traitements",
     "url": "https://hug.ch/sites/interhug/files/technique_soins/pdf/a3_escarres_prevention.pdf",
     "lang": "fr"},
    {"file": "msss_symptomes_comportementaux_2012.pdf", "year": 2012,
     "title": "MSSS Québec – Symptômes comportementaux (approche adaptée à la personne âgée en milieu hospitalier)",
     "url": "https://publications.msss.gouv.qc.ca/msss/fichiers/2012/12-830-09W.pdf",
     "lang": "fr"},
    {"file": "chuv_etat_confusionnel_aigu_2022.pdf", "year": 2022,
     "title": "CHUV – État confusionnel aigu chez la personne âgée hospitalisée",
     "url": "https://www.chuv.ch/fileadmin/sites/ger/documents/2024_QS_ECA.pdf",
     "lang": "fr"},
    {"file": "ciusss_antipsychotiques_2021.pdf", "year": 2021,
     "title": "CIUSSS Capitale-Nationale – Mesures diagnostiques lors d'un traitement aux antipsychotiques atypiques (protocole)",
     "url": "https://www.ciusss-capitalenationale.gouv.qc.ca/sites/d8/files/docs/ProfSante/OrdonnancesCollectives/PRO-2021-08-Initier-mesures-diagnostiques-therapeutique-Antipsychotique-atypique.pdf",
     "lang": "fr"},
    {"file": "ciusss_evaluation_douleur_2020.pdf", "year": 2020,
     "title": "CIUSSS Capitale-Nationale – Règle de soins infirmiers : évaluation de la douleur",
     "url": "https://www.ciusss-capitalenationale.gouv.qc.ca/sites/d8/files/docs/Aproposdenous/Partenaires/Outils-cliniques-milieux/RSI_evaluation-douleur.pdf",
     "lang": "fr"}]

def download_all():
    import truststore
    truststore.inject_into_ssl()
    PROTOCOLS_DIR.mkdir(parents=True, exist_ok=True)
    for source in SOURCES:
        path = PROTOCOLS_DIR / source["file"]
        if path.exists():
            print("already here:", source["file"])
            continue
        print("downloading:", source["file"])
        try:
            urllib.request.urlretrieve(source["url"], path)
        except urllib.error.URLError as err:
            print("  FAILED:", source["file"], "->", err)
            continue
        if not path.read_bytes().startswith(b"%PDF"):
            path.unlink()
            print("  NOT A PDF (probably an HTML page):", source["file"], "-> download it by hand")

if __name__ == "__main__":
    download_all()