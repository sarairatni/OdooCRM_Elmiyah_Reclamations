# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
class ReclamationCRM(models.Model):
    """
    Extension du modèle crm.lead pour la gestion des réclamations
    """
    _inherit = 'crm.lead'
    
    # ========================
    # CHAMPS RÉCLAMATION
    # ========================
    
    reclamation_id = fields.Char(
        string='N° Réclamation',
        readonly=True,
        copy=False,
        default='Nouveau'
    )
    
    type_reclamant = fields.Selection(
        [
            ('citoyen', 'Citoyen'),
            ('entreprise', 'Entreprise'),
        ],
        string='Type de Réclamant',
        required=True,
        default='citoyen'
    )
    
    # CRITIQUE : Ajouter groups directement sur le champ
    type_reclamation = fields.Selection(
        [
            ('commercial', 'Commercial'),
            ('technique', 'Technique'),
        ],
        string='Type de Réclamation',
        tracking=True,
        groups='almiyah_reclamations.group_responsable'  # ← ICI
    )
    
    agence_id = fields.Many2one(
        'hr.department',
        string='Agence',
        domain=[('parent_id', '!=', False)]
    )
    
    # CRITIQUE : Ajouter groups directement sur le champ
    commission_id = fields.Many2one(
        'almiyah.commission',
        string='Commission affectée',
        domain="[('agence_id', '=', agence_id), ('type_commission', '=', type_reclamation), ('state', '=', 'active')]",
    )
    
    raison_sociale = fields.Char(
        string='Raison Sociale',
        compute='_compute_raison_sociale',
        store=True
    )
    
    # Adresse complète
    commune = fields.Char(
        string='Commune',
        related='partner_id.city',
        store=True,
        readonly=False
    )
    
    wilaya = fields.Char(
        string='Wilaya',
        related='partner_id.state_id.name',
        store=True,
        readonly=False
    )
    
    street = fields.Char(
        string='Rue',
        related='partner_id.street',
        store=True,
        readonly=False
    )
    
    reclamation_state = fields.Selection(
        [
            ('nouvelle', 'Nouvelle'),
            ('en_cours', 'En cours de traitement'),
            ('en_attente_validation', 'En attente validation comptable'),
            ('traitee_commercial', 'Traitée - Commerciale'),
            ('traitee_technique', 'Traitée - Technique'),
            ('cloturee', 'Clôturée'),
        ],
        string='État Réclamation',
        default='nouvelle',
        tracking=True
    )
    is_readonly = fields.Boolean(
        string="Lecture seule",
        compute='_compute_is_readonly',
        store=False 
    )

    # ========================
    # CHAMPS PV DE RÉUNION
    # ========================
    
    pv_reunion_ids = fields.One2many(
        'almiyah.pv.reunion',
        'reclamation_id',
        string='PV de réunions'
    )
    
    pv_count = fields.Integer(
        string='Nombre de PV',
        compute='_compute_pv_count'
    )
    # ⭐ CHAMPS POUR LA VALIDATION COMPTABLE
    montant_dedommagement = fields.Monetary(
        string="Montant du dédommagement/remboursement",
        currency_field='company_currency_id',
        help="Montant décidé par la commission"
    )
    
    type_correction = fields.Selection([
        ('dedommagement', 'Dédommagement'),
        ('remboursement', 'Remboursement')
    ], string="Type de correction financière")
    
    company_currency_id = fields.Many2one(
        'res.currency',
        related='company_id.currency_id',
        readonly=True
    )
    
    # Lien avec la facture/avoir généré
    facture_rectificative_id = fields.Many2one(
        'account.move',
        string="Facture/Avoir généré",
        readonly=True,
        help="Facture ou avoir généré par le comptable"
    )
    
    comptable_validation_date = fields.Datetime(
        string="Date validation comptable",
        readonly=True
    )
    
    comptable_id = fields.Many2one(
        'res.users',
        string="Validé par",
        readonly=True
    )
    
    motif_refus_comptable = fields.Text(
        string="Motif du refus",
        help="Raison du refus par le comptable"
    )
    # ========================
    # MÉTHODES CALCULÉES
    # ========================
    @api.depends('pv_reunion_ids')
    def _compute_pv_count(self):
        """Calcule le nombre de PV de réunion"""
        for record in self:
            record.pv_count = len(record.pv_reunion_ids)

    @api.depends('partner_id', 'type_reclamant')
    def _compute_raison_sociale(self):
        """Calcule la raison sociale si le réclamant est une entreprise"""
        for record in self:
            if record.type_reclamant == 'entreprise' and record.partner_id:
                record.raison_sociale = record.partner_id.name
            else:
                record.raison_sociale = False
    
    @api.onchange('type_reclamant')
    def _onchange_type_reclamant(self):
        """Réinitialise le contact si on change le type de réclamant"""
        self.partner_id = False
        self.raison_sociale = False
    
    @api.onchange('partner_id')
    def _onchange_partner_id(self):
        """Remplir automatiquement les champs d'adresse"""
        if self.partner_id:
            if not self.email_from and self.partner_id.email:
                self.email_from = self.partner_id.email
            
            if not self.phone and self.partner_id.phone:
                self.phone = self.partner_id.phone
    
    # ========================
    # CRÉATION ET VALIDATION
    # ========================
    
    @api.model_create_multi
    def create(self, vals_list):
        """
        Surcharge de la méthode create pour :
        - Générer automatiquement le N° de réclamation
        - Forcer le type CRM à 'lead'
        - Renseigner automatiquement l'agence
        """
        for vals in vals_list:
            # Génération N° Réclamation
            if vals.get('reclamation_id', 'Nouveau') == 'Nouveau':
                vals['reclamation_id'] = self.env['ir.sequence'].next_by_code(
                    'almiyah.reclamation'
                ) or 'Nouveau'
            
            # Forcer le type CRM = lead (important pour affichage vue)
            vals['type'] = 'lead'
            
            # Renseigner automatiquement l'agence
            if not vals.get('agence_id'):
                user = self.env.user
                if user.company_id:
                    vals['agence_id'] = user.company_id.partner_id.id
        
        return super().create(vals_list)
    
    def action_valider_reclamation(self):
        """
        Action pour valider une réclamation
        Change l'état de 'nouvelle' à 'en_cours'
        """
        for record in self:
            if record.reclamation_state == 'nouvelle':
                record.reclamation_state = 'en_cours'
        return True
    
    @api.onchange('agence_id', 'type_reclamation')
    def _onchange_agence_type(self):
        """Réinitialiser la commission si l'agence ou le type change"""
        if self.commission_id:
            if (self.commission_id.agence_id != self.agence_id or 
                self.commission_id.type_commission != self.type_reclamation):
                self.commission_id = False
    
    # ========================
    # VALIDATION AUTOMATIQUE
    # ========================
    
    def write(self, vals):
        """
        Surcharge de write pour passer automatiquement à 'en_cours'
        quand type_reclamation ET commission_id sont remplis
        """
        res = super().write(vals)
        
        for record in self:
            # Si la réclamation est 'nouvelle' et que type + commission sont remplis
            if (record.reclamation_state == 'nouvelle' and 
                record.type_reclamation and 
                record.commission_id):
                record.reclamation_state = 'en_cours'
        
        return res

    @api.depends_context('uid')
    def _compute_is_readonly(self):
        for rec in self:
            rec.is_readonly = self.env.user.has_group('almiyah_reclamations.group_agent_commercial')
            is_readonly = fields.Boolean(compute='_compute_is_readonly')   

    # ========================
    # ACTIONS PV DE RÉUNION
    # ========================
    
    def action_creer_pv_reunion(self):
        """Créer un PV de réunion pour cette réclamation"""
        self.ensure_one()
        
        if not self.commission_id:
            raise models.ValidationError("Veuillez d'abord affecter une commission à cette réclamation.")
        
        pv = self.env['almiyah.pv.reunion'].create({
            'reclamation_id': self.id,
            'commission_id': self.commission_id.id,
            'membres_presents_ids': [(6, 0, self.commission_id.membre_ids.ids)],
            'ordre_du_jour': f"Étude de la réclamation {self.reclamation_id}\nObjet: {self.name}"
        })
        
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'almiyah.pv.reunion',
            'res_id': pv.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_view_pv_reunions(self):
        """Voir tous les PV de cette réclamation"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'PV de Réunions',
            'res_model': 'almiyah.pv.reunion',
            'view_mode': 'list,form',
            'domain': [('reclamation_id', '=', self.id)],
            'context': {'default_reclamation_id': self.id}
        }
    
    # ⭐ MÉTHODES POUR LE COMPTABLE
    
    def action_comptable_valider(self):
        """Le comptable valide et génère la facture/avoir"""
        self.ensure_one()
        
        # Vérifier que c'est bien un comptable
        if not self.env.user.has_group('almiyah_reclamations.group_comptable'):
            raise UserError("Seul le comptable peut valider.")
        
        # Vérifier qu'on est bien en attente validation
        if self.reclamation_state != 'en_attente_validation':
            raise UserError("Cette réclamation n'est pas en attente de validation.")
        
        # Vérifier les données
        if not self.montant_dedommagement or self.montant_dedommagement <= 0:
            raise UserError("Le montant doit être supérieur à 0.")
        
        if not self.type_correction:
            raise UserError("Le type de correction doit être spécifié.")
        
        if not self.partner_id:
            raise UserError("Le réclamant doit être renseigné.")
        
        # Générer la facture/avoir
        self._generer_facture_rectificative()
        
        # Mettre à jour l'état
        self.write({
            'reclamation_state': 'traitee_commercial',
            'comptable_validation_date': fields.Datetime.now(),
            'comptable_id': self.env.user.id,
        })
        
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Validation réussie',
                'message': f'Facture/Avoir généré avec succès. Réclamation {self.reclamation_id} traitée.',
                'type': 'success',
                'sticky': False,
            }
        }
    
    def action_comptable_refuser(self):
        """Le comptable refuse et renvoie en cours de traitement"""
        self.ensure_one()
        
        # Vérifier que c'est bien un comptable
        if not self.env.user.has_group('almiyah_reclamations.group_comptable'):
            raise UserError("Seul le comptable peut refuser.")
        
        # Vérifier qu'on est bien en attente validation
        if self.reclamation_state != 'en_attente_validation':
            raise UserError("Cette réclamation n'est pas en attente de validation.")
        
        # Ouvrir un wizard pour saisir le motif
        return {
            'name': 'Motif du refus',
            'type': 'ir.actions.act_window',
            'res_model': 'reclamation.refus.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_reclamation_id': self.id,
            }
        }
    
    def _generer_facture_rectificative(self):
        """Générer une facture ou un avoir selon le type"""
        self.ensure_one()
        
        # Déterminer le type de document
        if self.type_correction == 'remboursement':
            move_type = 'out_refund'  # Avoir client
            doc_name = "Avoir"
        else:  # dedommagement
            move_type = 'out_refund'  # Avoir aussi pour dédommagement
            doc_name = "Avoir de dédommagement"
        
        # Créer la facture/avoir
        facture = self.env['account.move'].create({
            'partner_id': self.partner_id.id,
            'move_type': move_type,
            'invoice_origin': f"Réclamation {self.reclamation_id}",
            'invoice_date': fields.Date.today(),
            'narration': f"{doc_name} suite à la réclamation {self.reclamation_id}\n{self.name}",
            'invoice_line_ids': [(0, 0, {
                'name': f"{self.type_correction.replace('_', ' ').title()} - {self.name}",
                'quantity': 1,
                'price_unit': self.montant_dedommagement,
                # Tu peux spécifier un compte comptable spécifique ici
                # 'account_id': self._get_compte_correction().id,
            })]
        })
        
        # Lier la facture à la réclamation
        self.facture_rectificative_id = facture.id
        
        return facture
       
    # ========================
    # NOUVELLE MÉTHODE : ENVOI EMAIL
    # ========================
    
    def action_envoyer_accuse_email(self):
        """
        Ouvre l'assistant d'envoi d'email avec le rapport en pièce jointe
        Cette méthode utilise le wizard standard d'Odoo pour plus de fiabilité
        """
        self.ensure_one()
        
        # Vérifier qu'il y a un email
        if not self.email_from:
            raise UserError(
                "Aucune adresse email n'est renseignée pour ce réclamant.\n"
                "Veuillez saisir l'email avant d'envoyer l'accusé de réception."
            )
        
        # Générer le PDF manuellement et l'attacher
        try:
            # Récupérer le rapport
            report = self.env['ir.actions.report']._get_report_from_name('almiyah_reclamations.accuse_reception')
            
            # Générer le PDF
            pdf_content, _ = report._render_qweb_pdf(self.ids)
            
            # Créer la pièce jointe
            attachment = self.env['ir.attachment'].create({
                'name': f'Accusé_Reception_{self.reclamation_id}.pdf',
                'type': 'binary',
                'datas': base64.b64encode(pdf_content),
                'res_model': self._name,
                'res_id': self.id,
                'mimetype': 'application/pdf'
            })
        except Exception as e:
            # Si la génération du PDF échoue, continuer sans pièce jointe
            # L'utilisateur pourra l'ajouter manuellement
            attachment = None
        
        # Préparer le corps de l'email
        nom_reclamant = self.partner_id.name if self.partner_id else "Cher(e) réclamant(e)"
        
        email_body = f"""
        <p>Bonjour {nom_reclamant},</p>
        
        <p>Nous accusons réception de votre réclamation enregistrée sous le numéro <strong>{self.reclamation_id}</strong>.</p>
        
        <p><strong>Objet :</strong> {self.name}</p>
        
        <p>Votre réclamation a été transmise à notre agence <strong>{self.agence_id.name if self.agence_id else 'compétente'}</strong> 
        et sera traitée dans les meilleurs délais.</p>
        
        <p>Vous trouverez en pièce jointe l'accusé de réception officiel que vous pouvez conserver pour le suivi de votre dossier.</p>
        
        <p>Nous vous remercions de votre confiance et restons à votre disposition pour toute information complémentaire.</p>
        
        <p>Cordialement,<br/>
        <strong>AlMiyah Djazaïr</strong></p>
        """
        
        # Ouvrir le wizard de composition d'email
        ctx = {
            'default_model': 'crm.lead',
            'default_res_ids': [self.id],
            'default_composition_mode': 'comment',
            'default_partner_ids': [(6, 0, [self.partner_id.id])] if self.partner_id else [],
            'default_email_to': self.email_from,  # Ajouter l'email du réclamant
            'default_subject': f'Accusé de réception - Réclamation {self.reclamation_id}',
            'default_body': email_body,
        }
        
        # Ajouter la pièce jointe si elle a été générée
        if attachment:
            ctx['default_attachment_ids'] = [(6, 0, [attachment.id])]
        
        return {
            'name': 'Envoyer l\'accusé de réception',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'mail.compose.message',
            'target': 'new',
            'context': ctx,
        }
    