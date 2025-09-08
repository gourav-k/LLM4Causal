"""
Specialized entity mapping for silk materials science.
This module provides detailed entity type mappings specifically for silk-related research.
"""

class SilkEntityMapper:
    def __init__(self):
        self.mapping = {
            # MATERIALS
            "SILK_PROTEIN": "material",  # e.g., silk fibroin, sericin, spider silk
            "SILK_SOURCE": "material",   # e.g., Bombyx mori, Nephila clavipes
            "SILK_FORM": "material",     # e.g., silk solution, regenerated silk
            "COMPOSITE": "material",      # e.g., silk-chitosan blend, silk-hydroxyapatite
            "SOLVENT": "material",       # e.g., HFIP, formic acid, ionic liquid
            
            # STRUCTURES
            "PROTEIN_STRUCTURE": "structure",  # e.g., β-sheet, α-helix, random coil
            "CRYSTALLINE_FORM": "structure",   # e.g., silk I, silk II
            "MORPHOLOGY": "structure",         # e.g., nanofibers, microspheres
            "HIERARCHICAL": "structure",       # e.g., fibrils, domains
            "NETWORK": "structure",            # e.g., crosslinked network, hydrogel network
            "SURFACE_FEATURE": "structure",    # e.g., roughness, porosity
            
            # PROPERTIES
            "MECHANICAL": "property",          # e.g., tensile strength, elastic modulus
            "RHEOLOGICAL": "property",         # e.g., viscosity, storage modulus
            "THERMAL": "property",             # e.g., thermal stability, degradation temperature
            "BIOLOGICAL": "property",          # e.g., biocompatibility, biodegradability
            "CHEMICAL": "property",            # e.g., molecular weight, isoelectric point
            "PHYSICAL": "property",            # e.g., density, crystallinity
            "SURFACE_PROPERTY": "property",    # e.g., hydrophobicity, surface energy
            "OPTICAL": "property",             # e.g., transparency, refractive index
            
            # PROCESSES
            "EXTRACTION": "process",           # e.g., degumming, dissolution
            "FABRICATION": "process",          # e.g., electrospinning, film casting
            "TREATMENT": "process",            # e.g., methanol treatment, water annealing
            "MODIFICATION": "process",         # e.g., chemical crosslinking, grafting
            "ASSEMBLY": "process",             # e.g., self-assembly, layer-by-layer
            "PROCESSING": "process",           # e.g., freeze-drying, ultrasonication
            "CHARACTERIZATION": "process",     # e.g., FTIR analysis, XRD measurement
            
            # CONDITIONS
            "ENVIRONMENTAL": "condition",      # e.g., humidity, temperature
            "SOLUTION": "condition",           # e.g., concentration, pH
            "PROCESSING_PARAM": "condition",   # e.g., voltage, flow rate
            "CHEMICAL_ENV": "condition",       # e.g., ionic strength, salt concentration
            "TEMPORAL": "condition",           # e.g., aging time, treatment duration
            "MECHANICAL_COND": "condition",    # e.g., strain rate, stress
        }
        
        # Specific examples for each category
        self.examples = {
            "material": {
                "silk_proteins": [
                    "silk fibroin",
                    "sericin",
                    "spider silk protein",
                    "recombinant silk",
                    "native silk"
                ],
                "sources": [
                    "Bombyx mori",
                    "Nephila clavipes",
                    "Antheraea pernyi",
                    "Antheraea mylitta"
                ],
                "forms": [
                    "regenerated silk",
                    "silk solution",
                    "silk hydrogel",
                    "silk film",
                    "silk scaffold"
                ],
                "composites": [
                    "silk-chitosan",
                    "silk-collagen",
                    "silk-hydroxyapatite",
                    "silk-PEG",
                    "silk-alginate"
                ]
            },
            "structure": {
                "protein_structures": [
                    "β-sheet",
                    "α-helix",
                    "random coil",
                    "turns",
                    "crystalline domain"
                ],
                "morphologies": [
                    "nanofibers",
                    "microspheres",
                    "porous structure",
                    "fibril alignment",
                    "crystalline domains"
                ]
            },
            "property": {
                "mechanical": [
                    "tensile strength",
                    "Young's modulus",
                    "elongation at break",
                    "toughness",
                    "storage modulus"
                ],
                "biological": [
                    "biocompatibility",
                    "biodegradability",
                    "cell adhesion",
                    "cell proliferation",
                    "immunogenicity"
                ]
            },
            "process": {
                "treatments": [
                    "methanol treatment",
                    "water annealing",
                    "ethanol immersion",
                    "steam sterilization",
                    "UV crosslinking"
                ],
                "fabrication": [
                    "electrospinning",
                    "film casting",
                    "freeze-drying",
                    "3D printing",
                    "self-assembly"
                ]
            },
            "condition": {
                "environmental": [
                    "temperature",
                    "humidity",
                    "pH",
                    "ionic strength",
                    "concentration"
                ],
                "processing": [
                    "shear rate",
                    "voltage",
                    "flow rate",
                    "pressure",
                    "treatment time"
                ]
            }
        }
    
    def map_entity_type(self, label: str) -> str:
        """
        Maps SciBERT entity labels to silk-specific entity types.
        
        Args:
            label (str): The original SciBERT entity label
            
        Returns:
            str: Mapped entity type (material, structure, property, process, or condition)
        """
        return self.mapping.get(label.upper(), "other")
    
    def get_examples(self, category: str, subcategory: str = None) -> list:
        """
        Get examples for a specific category and optional subcategory.
        
        Args:
            category (str): Main category (material, structure, property, process, or condition)
            subcategory (str, optional): Specific subcategory within the main category
            
        Returns:
            list: List of example entities
        """
        if subcategory:
            return self.examples.get(category, {}).get(subcategory, [])
        return [item for subcat in self.examples.get(category, {}).values() for item in subcat]
    
    def is_valid_entity(self, text: str, category: str) -> bool:
        """
        Check if an entity belongs to the specified category.
        
        Args:
            text (str): Entity text to check
            category (str): Category to check against
            
        Returns:
            bool: True if the entity belongs to the category
        """
        examples = self.get_examples(category)
        return any(example.lower() in text.lower() for example in examples)
