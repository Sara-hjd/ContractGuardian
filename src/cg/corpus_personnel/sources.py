"""Les 10 contrats du corpus personnel (D-034) : contrats publics EDGAR déposés à partir de 2022, hors CUAD.

Place dans le projet : démonstration et critère de recette 1 (contrat inédit). **Jamais utilisés pour
régler quoi que ce soit.** Ce fichier ne contient que des références (aucun texte de contrat).
"""

from dataclasses import dataclass

BASE = "https://www.sec.gov/Archives/edgar/data/"


@dataclass(frozen=True)
class ContratEdgar:
    """Un contrat du corpus personnel.

    Attributes:
        numero: Numéro dans D-034.
        cle: Nom de fichier (sans extension) dans ``data/raw/corpus_personnel/``.
        titre: Titre du contrat.
        societes: Parties principales.
        depot: Date de dépôt sur EDGAR.
        formulaire: Formulaire et pièce (par exemple « 10-Q, EX-10.2 »).
        type: Type de contrat.
        chemin: Chemin EDGAR après ``BASE`` (CIK / numéro de dépôt / fichier).
    """

    numero: int
    cle: str
    titre: str
    societes: str
    depot: str
    formulaire: str
    type: str
    chemin: str

    @property
    def url(self) -> str:
        """Lien EDGAR exact."""
        return BASE + self.chemin


CONTRATS: tuple[ContratEdgar, ...] = (
    ContratEdgar(1, "cp01_krispykreme_bakemark_distribution_2022", "Exclusive Distribution Agreement",
                 "Krispy Kreme Doughnut Corporation ; BakeMark USA LLC", "2022-05-11", "10-Q, EX-10.2",
                 "Distribution exclusive", "1857154/000185715422000072/exh102-distributioncontr.htm"),
    ContratEdgar(2, "cp02_somalogic_agilent_supply_2022", "LSG Microarray Supply Agreement (+ First Amendment)",
                 "SomaLogic, Inc. ; Agilent Technologies, Inc.", "2022-03-29", "10-K, EX-10.34",
                 "Fourniture + avenant (signé en 2019, déposé en 2022)",
                 "1837412/000162828022007711/a2021q4ex1034agilentsupply.htm"),
    ContratEdgar(3, "cp03_greenidge_infinitereality_msa_2023", "Master Services Agreement",
                 "Greenidge Generation Holdings Inc. ; Infinite Reality, Inc.", "2023-12-12", "8-K, EX-10.1",
                 "Prestation de services", "1844971/000162828023041278/ex101-greexirmasterservice.htm"),
    ContratEdgar(4, "cp04_qtimaging_nxc_distribution_v1_2024", "Distribution Agreement (version 1)",
                 "QT Imaging Holdings, Inc. ; NXC Imaging", "2024-06-25", "8-K, EX-10.1",
                 "Distribution (V1)", "1844505/000184450524000030/qti_nxcdistributionagreeme.htm"),
    ContratEdgar(5, "cp05_qtimaging_nxc_distribution_v2_2024", "Amended and Restated Distribution Agreement (version 2)",
                 "QT Imaging Holdings, Inc. ; NXC Imaging", "2024-12-12", "8-K, EX-10.1",
                 "Distribution (V2)", "1844505/000184450524000085/qti-nxcamendedandrestatedd.htm"),
    ContratEdgar(6, "cp06_qtimaging_canon_manufacturing_2025", "Manufacturing Agreement",
                 "QT Imaging Holdings, Inc. ; Canon Medical Systems Corporation", "2025-03-31", "10-K, EX-10.46",
                 "Fabrication sous contrat", "1844505/000184450525000038/ex1046manufacturingagreeme.htm"),
    ContratEdgar(7, "cp07_honest_ontex_manufacturing_2024", "Third Amended Contract Manufacturing Agreement",
                 "The Honest Company, Inc. ; Valor Brands LLC (Ontex)", "2024-03-08", "10-K, EX-10.20",
                 "Fabrication et fourniture", "1530979/000153097924000028/exhibit1020-ontex1124redac.htm"),
    ContratEdgar(8, "cp08_trxade_mutual_nda_2022", "Form of Mutual Nondisclosure Agreement",
                 "Trxade Health, Inc. (contrepartie en blanc)", "2022-04-01", "8-K, EX-10.3",
                 "Accord de confidentialité (modèle)", "1382574/000149315222008842/ex10-3.htm"),
    ContratEdgar(9, "cp09_eos_tetra_supply_2024", "Amended and Restated Manufacturing, Purchase and Supply Agreement",
                 "HI-POWER, LLC (Eos Energy) ; TETRA Technologies, Inc.", "2024-01-09", "8-K, EX-10.1",
                 "Fabrication, achat et fourniture", "1805077/000180507724000002/ex101tetraagreement.htm"),
    ContratEdgar(10, "cp10_avita_stedical_distribution_2024", "Exclusive Distribution Agreement",
                 "AVITA Medical Americas, LLC ; Stedical Scientific, Inc.", "2024-05-13", "10-Q, EX-10.1",
                 "Distribution exclusive", "1762303/000095017024058619/rcel-ex10_1.htm"),
)
