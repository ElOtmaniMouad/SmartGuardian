class SOSSensor:
    def read(self, activated=False):
        """Retourne l'état du bouton SOS."""
        return {
            "activated": activated
        }
