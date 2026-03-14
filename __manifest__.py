{
    'name': 'AlMiyah Réclamations',
    'version': '1.0',
    'category': 'CRM',
    'summary': 'Gestion des réclamations pour AlMiyah Djazair',
    'description': """
        Module de gestion des réclamations héritant du module CRM.
        Permet aux citoyens et entreprises de soumettre des réclamations.
    """,
    'author': 'Votre Nom',
    'website': 'https://www.almiyah.dz',
    'depends': [
        'crm',           # Module CRM de base (OBLIGATOIRE)
        'contacts',      # Module contacts pour res.partner
        'mail',          # Module mail pour le suivi et les pièces jointes
        'hr',            # Module ressources humaines pour les employés
        'base',          # Module de base Odoo
    ],
    'data': [
        'security/security_groups.xml',
        'security/ir.model.access.csv',
        'security/reclamation_security.xml', 
        'security/commission_security.xml', 


        'data/sequence.xml',  
        'data/commission_data.xml', 

        'report/reclamation_report.xml',
        'report/reclamation_report_template.xml',
        'report/pv_reunion_report.xml',
        'report/pv_reunion_report_template.xml',


            
        'views/refus_wizard_views.xml', 
        'views/reclamation_views.xml',   
        'views/commission_views.xml', 
        'views/pv_reunion_views.xml',

        'views/reclamation_menu.xml',

        ],
    'installable': True,
    'application': True,
    'auto_install': False,
}

