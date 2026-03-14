# -*- coding: utf-8 -*-
from odoo import models, fields, api

class PVReunion(models.Model):
    _name = 'almiyah.pv.reunion'
    _description = 'PV de Réunion Commission'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'date_reunion desc'
    
    name = fields.Char(
        string='N° PV',
        readonly=True,
        copy=False,
        default='Nouveau'
    )
    
    reclamation_id = fields.Many2one(
        'crm.lead',
        string='Réclamation',
        required=True,
        readonly=True,
        tracking=True
    )
    
    commission_id = fields.Many2one(
        'almiyah.commission',
        string='Commission',
        required=True,
        readonly=True,
        tracking=True
    )
    
    date_reunion = fields.Datetime(
        string='Date de la réunion',
        default=fields.Datetime.now,
        required=True,
        tracking=True
    )
    
    membres_presents_ids = fields.Many2many(
        'hr.employee',
        'pv_reunion_membre_present_rel',
        'pv_id',
        'employee_id',
        string='Membres présents',
        tracking=True
    )
    
    ordre_du_jour = fields.Text(
        string='Ordre du jour',
        tracking=True
    )
    
    notes = fields.Html(
        string='Notes de réunion',
        tracking=True
    )
    
    # ⭐ NOUVEAU CHAMP : Type de décision
    type_decision = fields.Selection([
        ('dedommagement', 'Dédommagement'),
        ('remboursement', 'Remboursement'),
        ('aucune', 'Aucune action financière')
    ], string='Type de Décision', tracking=True)
    
    # ⭐ NOUVEAU CHAMP : Montant de la décision
    montant_decision = fields.Monetary(
        string='Montant',
        currency_field='company_currency_id',
        tracking=True,
        help="Montant du dédommagement ou remboursement"
    )
    
    company_currency_id = fields.Many2one(
        'res.currency',
        string='Devise',
        related='reclamation_id.company_id.currency_id',
        readonly=True
    )
    
    # Le champ decisions devient un texte libre pour détails supplémentaires
    decisions = fields.Html(
        string='Détails de la décision',
        tracking=True,
        help="Détails supplémentaires sur la décision prise"
    )
    
    recommandations = fields.Html(
        string='Recommandations',
        tracking=True
    )
    
    state = fields.Selection([
        ('brouillon', 'Brouillon'),
        ('valide', 'Validé'),
        ('cloture', 'Clôturé')
    ], string='État', default='brouillon', tracking=True)
    
    # Champs related pour la vue
    reclamation_numero = fields.Char(
        related='reclamation_id.reclamation_id',
        string='N° Réclamation',
        readonly=True
    )
    
    reclamation_objet = fields.Char(
        related='reclamation_id.name',
        string='Objet Réclamation',
        readonly=True
    )
    
    reclamant_nom = fields.Char(
        related='reclamation_id.partner_id.name',
        string='Réclamant',
        readonly=True
    )
    
    commission_nom = fields.Char(
        related='commission_id.name',
        string='Nom Commission',
        readonly=True
    )
    
    commission_responsable = fields.Many2one(
        related='commission_id.responsable_id',
        string='Responsable Commission',
        readonly=True
    )
    
    reclamation_email = fields.Char(
        related='reclamation_id.email_from',
        string='Email',
        readonly=True
    )
    
    reclamation_phone = fields.Char(
        related='reclamation_id.phone',
        string='Téléphone',
        readonly=True
    )
    
    reclamation_commune = fields.Char(
        related='reclamation_id.commune',
        string='Commune',
        readonly=True
    )
    
    reclamation_type = fields.Selection(
        related='reclamation_id.type_reclamation',
        string='Type',
        readonly=True
    )
    
    # Méthodes d'action
    def action_valider(self):
        """Valider le PV"""
        for record in self:
            record.state = 'valide'
        return True
    
    def action_cloturer(self):
        """Clôturer le PV et passer en attente validation si décisio financière"""
        for record in self:
            record.state = 'cloture'
        
        # ⭐ Utiliser sudo() car c'est une action système
        reclamation = record.reclamation_id.sudo()
        
        # Si décision financière → en_attente_validation
        if record.type_decision in ['dedommagement', 'remboursement']:
            reclamation.write({
                'reclamation_state': 'en_attente_validation',
                'montant_dedommagement': record.montant_decision,
                'type_correction': record.type_decision,
            })
        else:
            # Pas de décision financière → clôturer directement
            if reclamation.type_reclamation == 'technique':
                new_state = 'traitee_technique'
            else:
                new_state = 'traitee_commercial'
            
            reclamation.reclamation_state = new_state
    
            return True
    
    def action_brouillon(self):
        """Remettre en brouillon"""
        for record in self:
            record.state = 'brouillon'
        return True
    
    @api.model_create_multi
    def create(self, vals_list):
        """Surcharge de la création pour générer le numéro de PV"""
        for vals in vals_list:
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('almiyah.pv.reunion') or 'Nouveau'
        return super().create(vals_list)