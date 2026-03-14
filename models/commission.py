from odoo import models, fields, api

class Commission(models.Model):
    _name = 'almiyah.commission'
    _description = 'Commission d\'intervention'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    
    name = fields.Char(
        string='Nom de la commission',
        required=True,
        tracking=True
    )
    
    type_commission = fields.Selection([
        ('technique', 'Technique'),
        ('commercial', 'Commercial')
    ], string='Type de commission', required=True, tracking=True)
    
    agence_id = fields.Many2one(
        'hr.department',
        string='Agence',
        required=True,
        tracking=True,
        domain=[('parent_id', '!=', False)]  # Seulement les sous-départements (agences)
    )
    
    responsable_id = fields.Many2one(
        'hr.employee',
        string='Responsable',
        required=True,
        tracking=True,
        domain="[('department_id', '=', agence_id), ('job_id.name', 'ilike', 'responsable')]"
    )
    
    membre_ids = fields.Many2many(
        'hr.employee',
        'commission_employee_rel',
        'commission_id',
        'employee_id',
        string='Membres',
        tracking=True
    )
    
    nb_membres = fields.Integer(
        string='Nombre de membres',
        compute='_compute_nb_membres',
        store=True
    )
    
    date_creation = fields.Date(
        string='Date de création',
        default=fields.Date.today,
        required=True,
        tracking=True
    )
    
    active = fields.Boolean(
        string='Active',
        default=True
    )
    
    state = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('active', 'Active'),
        ('archive', 'Archivée')
    ], string='État', default='brouillon', tracking=True)
    
    notes = fields.Text(string='Notes')
    
    @api.depends('membre_ids')
    def _compute_nb_membres(self):
        for record in self:
            record.nb_membres = len(record.membre_ids)
    
    @api.onchange('agence_id')
    def _onchange_agence_id(self):
        """Réinitialiser le responsable et les membres si l'agence change"""
        if self.agence_id:
            self.responsable_id = False
            self.membre_ids = [(5, 0, 0)]
    
    @api.onchange('type_commission', 'agence_id')
    def _onchange_type_commission(self):
        """Filtrer les membres selon le type de commission"""
        if self.type_commission and self.agence_id:
            # Réinitialiser les membres
            self.membre_ids = [(5, 0, 0)]
            
            # Retourner le domaine pour filtrer les employés
            if self.type_commission == 'technique':
                return {
                    'domain': {
                        'membre_ids': [
                            ('department_id', '=', self.agence_id.id),
                            ('job_id.name', 'ilike', 'technicien')
                        ]
                    }
                }
            elif self.type_commission == 'commercial':
                return {
                    'domain': {
                        'membre_ids': [
                            ('department_id', '=', self.agence_id.id),
                            '|',
                            ('job_id.name', 'ilike', 'commercial'),
                            ('job_id.name', 'ilike', 'comptable')
                        ]
                    }
                }
    
    @api.constrains('membre_ids', 'type_commission')
    def _check_membres_type(self):
        """Vérifier que les membres correspondent au type de commission"""
        for record in self:
            if record.type_commission == 'technique':
                for membre in record.membre_ids:
                    if membre.job_id and 'technicien' not in membre.job_id.name.lower():
                        raise models.ValidationError(
                            f"L'employé {membre.name} n'est pas un technicien. "
                            "Seuls les techniciens peuvent être dans une commission technique."
                        )
            elif record.type_commission == 'commercial':
                for membre in record.membre_ids:
                    if membre.job_id:
                        job_name = membre.job_id.name.lower()
                        if 'commercial' not in job_name and 'comptable' not in job_name:
                            raise models.ValidationError(
                                f"L'employé {membre.name} n'est ni commercial ni comptable. "
                                "Seuls les commerciaux et comptables peuvent être dans une commission commerciale."
                            )
    
    @api.constrains('membre_ids')
    def _check_nb_membres(self):
        """Vérifier qu'il y a au moins 2 membres"""
        for record in self:
            if record.state != 'brouillon' and len(record.membre_ids) < 2:
                raise models.ValidationError(
                    "Une commission doit avoir au moins 2 membres pour être activée."
                )
    
    def action_activer(self):
        """Activer la commission"""
        self.ensure_one()
        if len(self.membre_ids) < 2:
            raise models.ValidationError(
                "Une commission doit avoir au moins 2 membres pour être activée."
            )
        self.state = 'active'
    
    def action_archiver(self):
        """Archiver la commission"""
        self.ensure_one()
        self.state = 'archive'
        self.active = False
    
    def action_brouillon(self):
        """Remettre en brouillon"""
        self.ensure_one()
        self.state = 'brouillon'
        self.active = True