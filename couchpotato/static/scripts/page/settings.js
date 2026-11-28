// Settings views (board #108): Classic (the old look) / Tabs / Overview. Settings -> Screens -> Settings, or the switch
// at the top. Both new views are CSS over the same DOM (every option, enabler and test button keeps working); Overview
// adds one card per section at /settings/ and shows the section, Tabs-styled, once a card is opened.
var SettingsViewsStyle = [
	'.page.settings.sv{--line:#e2e2e2;--muted:#666;--soft:#eee;--accent:#ac0000}',
	'.dark .page.settings.sv{--line:#404040;--muted:#aaa;--soft:#383838;--accent:#f85c22}',
	'.page.settings .sv-seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;overflow:hidden;font-size:12.5px;margin-left:auto;margin-right:16px;flex:none}',
	'.page.settings .sv-seg button{border:0;background:transparent;color:inherit;opacity:.75;font:inherit;padding:6px 11px;cursor:pointer;white-space:nowrap}',
	'.page.settings .sv-seg button.on{background:var(--accent);color:#fff;opacity:1}',
	'.page.settings .sv-ov,.page.settings .sv-back{display:none}',
	// Tabs (and an opened Overview section)
	'.page.settings.sv-styled ul.tabs{font-size:15px;margin:0;padding:8px 0;min-width:180px;border-right:1px solid var(--line);align-self:flex-start}',
	'.page.settings.sv-styled ul.tabs li > a{display:block;padding:8px 20px;color:inherit;opacity:.85;border-left:3px solid transparent}',
	'.page.settings.sv-styled ul.tabs li.active > a{color:var(--accent);opacity:1;font-weight:600;border-left-color:var(--accent)}',
	'.page.settings.sv-styled ul.tabs ul.subtabs a{font-size:13px;padding:5px 20px 5px 34px}',
	'.page.settings.sv-styled form.containers{padding:16px 24px 40px;margin:0;min-width:0}',
	'.page.settings.sv-styled fieldset{padding:0;margin:0 0 12px;border-radius:6px}',
	'.page.settings.sv-styled fieldset > h2{background:var(--soft);border-radius:6px;padding:13px 16px;font-size:15px;font-weight:600;align-items:center;gap:4px 10px;margin:0 0 4px}',
	'.page.settings.sv-styled fieldset > h2 .hint{font-size:13px;font-weight:400;color:var(--muted)}',
	'.page.settings.sv-styled .option_list{margin-top:0;background:transparent}',
	'.page.settings.sv-styled .option_list fieldset:after{display:none}',
	'.page.settings.sv-styled fieldset.enabler > .ctrlHolder:first-child{right:14px;top:12px;padding:0;border:0;margin:0}',
	'.page.settings.sv-styled fieldset.enabler > :first-child ~ h2,.page.settings.sv-styled .option_list fieldset.disabled > h2{margin-right:0;padding:13px 80px 13px 16px}',
	'.page.settings.sv-styled fieldset.enabler.disabled:hover{background:transparent}',
	'.page.settings.sv-styled fieldset.enabler.disabled:hover > h2{outline:1px solid var(--line)}',
	'.page.settings.sv-styled fieldset .ctrlHolder{padding:10px 16px;border-bottom:1px solid var(--line)}',
	'.page.settings.sv-styled fieldset .ctrlHolder:nth-child(2){margin-top:0}',
	'.page.settings.sv-styled fieldset .ctrlHolder > label{min-width:180px;font-weight:600;font-size:13.5px}',
	'.page.settings.sv-styled fieldset .ctrlHolder .formHint{font-size:13px;color:var(--muted)}',
	// Overview
	'.page.settings.sv-v-overview.active .scroll_content{flex-direction:column}',
	'.page.settings.sv-v-overview.active .scroll_content > *{flex:none}',
	'.page.settings.sv-styled.sv-v-overview ul.tabs{display:none}',
	'.page.settings.sv-v-overview .sv-back{display:block;align-self:flex-start;margin:16px 24px 0;font-size:13.5px;color:var(--accent)}',
	'.page.settings.sv-v-overview.sv-index .sv-back,.page.settings.sv-v-overview.sv-index form.containers{display:none}',
	'.page.settings.sv-v-overview.sv-index .sv-ov{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;padding:16px 24px 40px}',
	'.page.settings .sv-card{display:block;background:var(--soft);border-radius:6px;padding:14px 16px;color:inherit;text-decoration:none;min-width:0}',
	'.page.settings .sv-card:hover{outline:2px solid var(--accent)}',
	'.page.settings .sv-card h3{display:flex;justify-content:space-between;font-size:15px;font-weight:600;margin:0 0 6px}',
	'.page.settings .sv-card .sv-sum{font-size:13px;color:var(--muted);overflow-wrap:anywhere}',
	'.page.settings .sv-card .sv-on{display:inline-block;margin-top:8px;font-size:11.5px;font-weight:700;padding:1px 6px;border-radius:3px;background:var(--accent);color:#fff}',
	// Phone: the menu becomes wrapped chips, the switch drops the advanced label
	'@media (max-width:820px){',
	'.page.settings.sv .navigation .advanced_toggle span{display:none}',
	'.page.settings .sv-seg{margin-right:6px;font-size:12px}',
	'.page.settings .sv-seg button{padding:5px 5px}',
	'.page.settings.sv .navigation h2{padding-right:8px}',
	'.page.settings.sv-styled ul.tabs{display:flex;flex-wrap:wrap;gap:6px;border:0;padding:8px 8px 4px;min-width:0}',
	'.page.settings.sv-styled ul.tabs li,.page.settings.sv-styled ul.tabs ul.subtabs{display:contents}',
	'.page.settings.sv-styled ul.tabs li > a,.page.settings.sv-styled ul.tabs ul.subtabs a{padding:4px 10px;border:1px solid var(--line);border-radius:14px;font-size:13px}',
	'.page.settings.sv-styled ul.tabs li.active > a{background:var(--accent);border-color:var(--accent);color:#fff}',
	'.page.settings.sv-styled form.containers{padding:8px 8px 40px}',
	'.page.settings.sv-styled fieldset .ctrlHolder{padding:8px 4px 8px 10px}',
	'.page.settings.sv-v-overview.sv-index .sv-ov{padding:12px 8px 40px;grid-template-columns:1fr}',
	'.page.settings.sv-v-overview .sv-back{margin:12px 8px 0}',
	'}'
].join('');

Page.Settings = new Class({

	Extends: PageBase,

	order: 50,
	name: 'settings',
	title: 'Change settings.',
	wizard_only: false,

	tabs: {},
	lists: {},
	current: 'about',
	has_tab: false,

	open: function(action, params){
		var self = this;
		self.action = action == 'index' ? self.default_action : action;
		self.params = params;
		self.at_index = !action || action == 'index';

		if(!self.data)
			self.getData(self.create.bind(self));
		else {
			self.openTab(action);
			self.markView();
		}

		App.getBlock('navigation').activate(self.name);
	},

	openTab: function(action){
		var self = this;
		action = (action == 'index' ? 'about' : action) || self.action;

		if(self.current)
			self.toggleTab(self.current, true);

		var tab = self.toggleTab(action);
		self.current = tab == self.tabs.general ? 'general' : action;

	},

	toggleTab: function(tab_name, hide){
		var self = this;

		var a = hide ? 'removeClass' : 'addClass';
		var c = 'active';

		tab_name = tab_name.split('/')[0];
		var t = self.tabs[tab_name] || self.tabs[self.action] || self.tabs.general;

		// Subtab
		var subtab = null;
		Object.each(self.params, function(param, subtab_name){
			subtab = param;
		});

		self.content.getElements('li.'+c+' , .tab_content.'+c).each(function(active){
			active.removeClass(c);
		});

		if(t.subtabs[subtab]){
			t.tab[a](c);
			t.subtabs[subtab].tab[a](c);
			t.subtabs[subtab].content[a](c);

			if(!hide)
				t.subtabs[subtab].content.fireEvent('activate');
		}
		else {
			t.tab[a](c);
			t.content[a](c);

			if(!hide)
				t.content.fireEvent('activate');
		}

		return t;
	},

	getData: function(onComplete){
		var self = this;

		if(onComplete)
			Api.request('settings', {
				'useSpinner': true,
				'spinnerOptions': {
					'target': self.content
				},
				'onComplete': function(json){
					self.data = json;
					onComplete(json);
				}
			});

		return self.data;
	},

	getValue: function(section, name){
		var self = this;
		try {
			return self.data.values[section][name];
		}
		catch(e){
			return '';
		}
	},

	showAdvanced: function(){
		var self = this;

		var c = self.advanced_toggle.checked ? 'addClass' : 'removeClass';
		self.el[c]('show_advanced');

		Cookie.write('advanced_toggle_checked', +self.advanced_toggle.checked, {'duration': 365});
	},

	sortByOrder: function(a, b){
		return (a.order || 100) - (b.order || 100);
	},

	create: function(json){
		var self = this;

		self.navigation = new Element('div.navigation').adopt(
			new Element('h2[text=Settings]'),
			new Element('div.advanced_toggle').adopt(
				new Element('span', {
					'text': 'Show advanced'
				}),
				new Element('label.switch').adopt(
					self.advanced_toggle = new Element('input[type=checkbox]', {
						'checked': +Cookie.read('advanced_toggle_checked'),
						'events': {
							'change': self.showAdvanced.bind(self)
						}
					}),
					new Element('div.toggle')
				)
			)
		);

		self.tabs_container = new Element('ul.tabs');

		self.containers = new Element('form.uniForm.containers', {
			'events': {
				'click:relay(.enabler.disabled h2)': function(e, el){
					el.getPrevious().getElements('.check').fireEvent('click');
				}
			}
		});
		self.showAdvanced();

		// Add content to tabs
		var options = [];
		Object.each(json.options, function(section, section_name){
			section.section_name = section_name;
			options.include(section);
		});

		options.stableSort(self.sortByOrder).each(function(section){
			var section_name = section.section_name;

			// Add groups to content
			section.groups.stableSort(self.sortByOrder).each(function(group){
				if(group.hidden) return;

				if(self.wizard_only && !group.wizard)
					return;

				// Create tab
				if(!self.tabs[group.tab] || !self.tabs[group.tab].groups)
					self.createTab(group.tab, {});
				var content_container = self.tabs[group.tab].content;

				// Create subtab
				if(group.subtab){
					if(!self.tabs[group.tab].subtabs[group.subtab])
						self.createSubTab(group.subtab, group, self.tabs[group.tab], group.tab);
					content_container = self.tabs[group.tab].subtabs[group.subtab].content;
				}

				if(group.list && !self.lists[group.list]){
					self.lists[group.list] = self.createList(content_container);
				}

				// Create the group
				if(!self.tabs[group.tab].groups[group.name])
					self.tabs[group.tab].groups[group.name] = self.createGroup(group)
						.inject(group.list ? self.lists[group.list] : content_container)
						.addClass('section_'+section_name);

				// Create list if needed
				if(group.type && group.type == 'list'){
					if(!self.lists[group.name])
						self.lists[group.name] = self.createList(content_container);
					else
						self.lists[group.name].inject(self.tabs[group.tab].groups[group.name]);
				}

				// Add options to group
				group.options.stableSort(self.sortByOrder).each(function(option){
					if(option.hidden) return;
					var class_name = (option.type || 'string').capitalize();
					var input = new Option[class_name](section_name, option.name, self.getValue(section_name, option.name), option);
						input.inject(self.tabs[group.tab].groups[group.name]);
						input.fireEvent('injected');
				});

			});
		});

		requestTimeout(function(){
			self.el.grab(
				self.navigation
			);

			self.content.adopt(
				self.tabs_container,
				self.containers
			);

			self.fireEvent('create');
			self.openTab();
			self.createViews();
		}, 0);

	},

	VIEWS: [['tabs', '\u2261 Tabs'], ['overview', '\u25A6 Overview'], ['classic', '\u27F2 Classic']],

	savedView: function(){
		var v = (App.getOption('screens') || {}).settings_view;
		return ['classic', 'tabs', 'overview'].indexOf(v) > -1 ? v : 'classic';
	},

	// Only the real Settings page: the wizard extends this class and keeps its own look
	createViews: function(){
		var self = this;
		if(self.name != 'settings' || self.seg) return;
		if(!$('settingsviews_style'))
			new Element('style#settingsviews_style', {'type': 'text/css', 'text': SettingsViewsStyle}).inject(document.head);

		self.view = self.savedView();
		self.el.addClass('sv');
		self.seg = new Element('div.sv-seg').inject(self.navigation.getElement('h2'), 'after');
		self.VIEWS.each(function(v){
			new Element('button', {'type': 'button', 'text': v[1], 'data-view': v[0],
				'events': {'click': function(){ self.pickView(v[0], true); }}}).inject(self.seg);
		});

		self.back = new Element('a.sv-back', {'href': App.createUrl(self.name), 'text': '\u2039 All settings'}).inject(self.content, 'top');
		self.overview = new Element('div.sv-ov').inject(self.content);

		// Settings -> Screens -> Settings changes it too
		App.addEvent('setting.save.screens.settings_view', function(value){ self.pickView(value, false); });

		self.markView();
	},

	pickView: function(view, save){
		var self = this;
		if(['classic', 'tabs', 'overview'].indexOf(view) < 0 || self.view == view) return;
		self.view = view;
		self.markView();

		var screens = App.getOption('screens');
		if(screens) screens.settings_view = view;
		// Keep Settings -> Screens -> Settings showing the same choice
		var select = self.el.getElement('.screens_settings_view select');
		if(select && save) select.set('value', view);
		if(save)
			Api.request('settings.save', {'data': {'section': 'screens', 'name': 'settings_view', 'value': view}});
	},

	markView: function(){
		var self = this;
		if(!self.seg) return;
		['classic', 'tabs', 'overview'].each(function(v){ self.el.removeClass('sv-v-' + v); });
		self.el.addClass('sv-v-' + self.view);
		self.el[self.view == 'classic' ? 'removeClass' : 'addClass']('sv-styled');
		self.el[self.at_index ? 'addClass' : 'removeClass']('sv-index');
		self.seg.getElements('button').each(function(b){
			b[b.get('data-view') == self.view ? 'addClass' : 'removeClass']('on');
		});
		if(self.view == 'overview' && self.at_index) self.renderOverview();
	},

	// One card per section, from the live page: what is switched on, or the groups it holds
	renderOverview: function(){
		var self = this;
		self.overview.empty();
		self.tabs_container.getChildren('li').each(function(li){
			var name = (li.className.match(/(?:^|\s)t_(\S+)/) || [])[1];
			var tab = name && self.tabs[name];
			if(!tab || !tab.content) return;

			var contents = [tab.content];
			Object.each(tab.subtabs || {}, function(sub){ if(sub.content) contents.push(sub.content); });

			var on = [], groups = [], has_enablers = false, enablers = 0, show_adv = self.el.hasClass('show_advanced');
			contents.each(function(c){
				c.getElements('fieldset').each(function(f){
					var label = f.getElement('.group_label');
					label = label ? label.get('text').trim() : '';
					if(!label) return;
					if(f.hasClass('enabler')){
						has_enablers = true;
						enablers++;
						if(!f.hasClass('disabled')) on.include(label);
					}
					else if(show_adv || !f.hasClass('advanced'))
						groups.include(label);
				});
			});

			var sum, badge = null, sum_el;
			var list = function(items){ return items.slice(0, 4).join(', ') + (items.length > 4 ? ' +' + (items.length - 4) + ' more' : ''); };
			if(name == 'about')
				sum = '';
			else if(has_enablers && enablers >= groups.length)
				sum = on.length ? list(on) : 'Nothing switched on';
			else if(has_enablers)
				// Plain groups plus a switch or two (General: Basics, History, Updater): name them, tick what is on
				sum = list(groups.concat(on.map(function(l){ return l + ' \u2713'; })));
			else
				sum = list(groups);
			if(has_enablers && on.length) badge = on.length + ' on';

			new Element('a.sv-card', {'href': App.createUrl(self.name + '/' + name)}).adopt(
				new Element('h3').adopt(new Element('span', {'text': tab.label || name.capitalize()}), new Element('span', {'text': '\u203A'})),
				sum_el = new Element('div.sv-sum', {'text': sum || '\u00A0'}),
				badge ? new Element('span.sv-on', {'text': badge}) : null
			).inject(self.overview);

			// About fills its version a moment after the page loads
			if(name == 'about'){
				var v = tab.content.getElement('.version');
				var fill = function(tries){
					var text = v ? v.get('text') : '';
					if(text && text.indexOf('...') < 0) sum_el.set('text', 'Version ' + text);
					else if(tries) requestTimeout(function(){ fill(tries - 1); }, 1000);
				};
				fill(60);
			}
		});
	},

	createTab: function(tab_name, tab){
		var self = this;

		if(self.tabs[tab_name] && self.tabs[tab_name].tab)
			return self.tabs[tab_name].tab;

		var label = tab.label || (tab.name || tab_name).capitalize();
		var tab_el = new Element('li.t_'+tab_name).adopt(
			new Element('a', {
				'href': App.createUrl(self.name+'/'+tab_name),
				'text': label
			}).adopt()
		).inject(self.tabs_container);

		var new_tag = App.newTag(self.name + '.' + tab_name);
		if(new_tag) new_tag.inject(tab_el.getElement('a'));

		if(!self.tabs[tab_name])
			self.tabs[tab_name] = {
				'label': label
			};

		self.tabs[tab_name] = Object.merge(self.tabs[tab_name], {
			'tab': tab_el,
			'subtabs': {},
			'content': new Element('div.tab_content.tab_' + tab_name).inject(self.containers),
			'groups': {}
		});

		return self.tabs[tab_name];

	},

	createSubTab: function(tab_name, tab, parent_tab, parent_tab_name){
		var self = this;

		if(parent_tab.subtabs[tab_name])
			return parent_tab.subtabs[tab_name];

		if(!parent_tab.subtabs_el)
			parent_tab.subtabs_el = new Element('ul.subtabs').inject(parent_tab.tab);

		var label = tab.subtab_label || tab_name.replace('_', ' ').capitalize();
		var tab_el = new Element('li.t_'+tab_name).adopt(
			new Element('a', {
				'href': App.createUrl(self.name+'/'+parent_tab_name+'/'+tab_name),
				'text': label
			}).adopt()
		).inject(parent_tab.subtabs_el);

		if(!parent_tab.subtabs[tab_name])
			parent_tab.subtabs[tab_name] = {
				'label': label
			};

		parent_tab.subtabs[tab_name] = Object.merge(parent_tab.subtabs[tab_name], {
			'tab': tab_el,
			'content': new Element('div.tab_content.tab_'+tab_name).inject(self.containers),
			'groups': {}
		});

		return parent_tab.subtabs[tab_name];

	},

	createGroup: function(group){
		var hint;

		if((typeOf(group.description) == 'array')){
			hint = new Element('span.hint.more_hint', {
				'html': group.description[0]
			});

			createTooltip(group.description[1]).inject(hint);
		}
		else {
			hint = new Element('span.hint', {
				'html': group.description || ''
			});
		}

		var icon;
		if(group.icon){
			icon = new Element('span.icon').grab(new Element('img', {
				'src': 'data:image/png;base64,' + group.icon
			}));
		}

		var label = new Element('span.group_label', {
			'text': group.label || (group.name).capitalize()
		});

		return new Element('fieldset', {
			'class': (group.advanced ? 'inlineLabels advanced' : 'inlineLabels') + ' group_' + (group.name || '') + ' subtab_' + (group.subtab || '')
		}).grab(
			new Element('h2').adopt(icon, label, hint)
		);

	},

	createList: function(content_container){
		return new Element('div.option_list').inject(content_container);
	}

});

var OptionBase = new Class({

	Implements: [Options, Events],

	klass: '',
	focused_class: 'focused',
	save_on_change: true,
	read_only: false,

	initialize: function(section, name, value, options){
		var self = this;
		self.setOptions(options);

		self.section = section;
		self.name = name;
		self.value = self.previous_value = value;
		self.read_only = !(options && !options.readonly);

		self.createBase();
		self.create();
		self.createHint();
		self.setAdvanced();

		// Add focus events
		self.input.addEvents({
			'change': self.changed.bind(self),
			'keyup': self.changed.bind(self)
		});

		self.addEvent('injected', self.afterInject.bind(self));

	},

	/**
	 * Create the element
	 */
	createBase: function(){
		var self = this;
		self.el = new Element('div.ctrlHolder.' +
			self.section + '_' + self.name +
			(self.klass ? '.' + self.klass : '') +
			(self.read_only ? '.read_only' : '')
		);
	},

	create: function(){
	},

	createLabel: function(){
		var self = this;
		return new Element('label', {
			'text': (self.options.label || self.options.name.replace('_', ' ')).capitalize()
		});
	},

	setAdvanced: function(){
		this.el.addClass(this.options.advanced ? 'advanced' : '');
	},

	createHint: function(){
		var self = this;
		if(self.options.description){

			if((typeOf(self.options.description) == 'array')){
				var hint = new Element('p.formHint.more_hint', {
					'html': self.options.description[0]
				}).inject(self.el);

				createTooltip(self.options.description[1]).inject(hint);
			}
			else {
				new Element('p.formHint', {
					'html': self.options.description || ''
				}).inject(self.el);
			}
		}
	},

	afterInject: function(){
	},

	// Element has changed, do something
	changed: function(){
		var self = this;

		if(self.getValue() != self.previous_value){
			if(self.save_on_change){
				if(self.changed_timer) clearRequestTimeout(self.changed_timer);
				self.changed_timer = requestTimeout(self.save.bind(self), 300);
			}
			self.fireEvent('change');
		}

	},

	save: function(){
		var self = this,
			value = self.getValue(),
			ro = self.read_only;

		if (ro) {
			console.warn('Unable to save readonly-option ' + self.section + '.' + self.name);
			return;
		}

		// Screens views: pages not opened yet read App.getOption('screens') when they first build, so keep it current
		var screens = App.getOption('screens');
		if(self.section == 'screens' && screens && /_(view|backdrop)$/.test(self.name))
			screens[self.name] = value;

		App.fireEvent('setting.save.'+self.section+'.'+self.name, value);

		Api.request('settings.save', {
			'data': {
				'section': self.section,
				'name': self.name,
				'value': value
			},
			'useSpinner': true,
			'spinnerOptions': {
				'target': self.el
			},
			'onComplete': self.saveCompleted.bind(self)
		});

	},

	saveCompleted: function(json){
		var self = this;

		var sc = json.success ? 'save_success' : 'save_failed';

		self.previous_value = self.getValue();
		self.el.addClass(sc);

		requestTimeout(function(){
			self.el.removeClass(sc);
		}, 3000);
	},

	setName: function(name){
		this.name = name;
	},

	postName: function(){
		var self = this;
		return self.section + '[' + self.name + ']';
	},

	getValue: function(){
		var self = this;
		return self.input.get('value');
	},

	getSettingValue: function(){
		return this.value;
	},

	inject: function(el, position){
		this.el.inject(el, position);
		return this.el;
	},

	toElement: function(){
		return this.el;
	}
});

var Option = {};
Option.String = new Class({
	Extends: OptionBase,

	type: 'string',

	create: function(){
		var self = this;

		if(self.read_only){
			self.input = new Element('span', {
				'text': self.getSettingValue()
			});
		}
		else {
			self.input = new Element('input', {
				'type': 'text',
				'name': self.postName(),
				'value': self.getSettingValue(),
				'placeholder': self.getPlaceholder()
			});
		}

		self.el.adopt(
			self.createLabel(),
			self.input
		);
	},

	getPlaceholder: function(){
		return this.options.placeholder;
	}
});

Option.Dropdown = new Class({
	Extends: OptionBase,

	create: function(){
		var self = this;

		self.el.adopt(
			self.createLabel(),
			new Element('div.select_wrapper.icon-dropdown').grab(
				self.input = new Element('select', {
					'name': self.postName(),
					'readonly' : self.read_only,
					'disabled' : self.read_only
				})
			)
		);

		Object.each(self.options.values, function(value){
			new Element('option', {
				'text': value[0],
				'value': value[1]
			}).inject(self.input);
		});

		self.input.set('value', self.getSettingValue());
	}
});

Option.Checkbox = new Class({
	Extends: OptionBase,

	type: 'checkbox',

	create: function(){
		var self = this;

		var randomId = 'r-' + randomString();

		self.el.adopt(
			self.createLabel().set('for', randomId),
			self.input = new Element('input', {
				'name': self.postName(),
				'type': 'checkbox',
				'checked': self.getSettingValue(),
				'id': randomId,
				'readonly' : self.read_only,
				'disabled' : self.read_only
			})
		);

	},

	getValue: function(){
		var self = this;
		return +self.input.checked;
	}
});

Option.Password = new Class({
	Extends: Option.String,
	type: 'password',

	create: function(){
		var self = this;

		self.el.adopt(
			self.createLabel(),
			self.input = new Element('input', {
				'type': 'text',
				'name': self.postName(),
				'value': self.getSettingValue() ? '********' : '',
				'placeholder': self.getPlaceholder(),
				'readonly' : self.read_only,
				'disabled' : self.read_only
			})
		);

		self.input.addEvent('focus', function(){
			self.input.set('value', '');
			self.input.set('type', 'password');
		});

	}
});

Option.Bool = new Class({
	Extends: Option.Checkbox
});

Option.Enabler = new Class({
	Extends: Option.Bool,

	create: function(){
		var self = this;

		self.el.adopt(
			new Element('label.switch').adopt(
				self.input = new Element('input', {
					'type': 'checkbox',
					'checked': self.getSettingValue(),
					'id': 'r-'+randomString(),
					'readonly' : self.read_only,
					'disabled' : self.read_only,
				}),
				new Element('div.toggle')
			)
		);

	},

	changed: function(){
		this.parent();
		this.checkState();
	},

	checkState: function(){
		var self = this,
			enabled = self.getValue();

		self.parentFieldset[ enabled ? 'removeClass' : 'addClass']('disabled');

		//if(self.parentList)
		//	self.parentFieldset.inject(self.parentList.getElement('h3'), enabled ? 'before' : 'after');

	},

	afterInject: function(){
		var self = this;

		self.parentFieldset = self.el.getParent('fieldset').addClass('enabler');
		self.parentList = self.parentFieldset.getParent('.option_list');
		self.el.inject(self.parentFieldset, 'top');
		self.checkState();
	}

});

Option.Int = new Class({
	Extends: Option.String
});

Option.Float = new Class({
	Extends: Option.Int
});

Option.Directory = new Class({

	Extends: OptionBase,

	type: 'span',
	browser: null,
	save_on_change: false,
	use_cache: false,
	current_dir: '',

	create: function(){
		var self = this;
		if (self.read_only) {
			// create disabled textbox:
			self.el.adopt(
				self.createLabel(),
				self.input = new Element('input', {
					'type': 'text',
					'name': self.postName(),
					'value': self.getSettingValue(),
					'readonly' : true,
					'disabled' : true
				})
			);
		} else {
			self.el.adopt(
				self.createLabel(),
				self.directory_inlay = new Element('span.directory', {
					'events': {
						'click': self.showBrowser.bind(self)
					}
				}).adopt(
					self.input = new Element('input', {
						'value': self.getSettingValue(),
						'readonly' : self.read_only,
						'disabled' : self.read_only,
						'events': {
							'change': self.filterDirectory.bind(self),
							'keydown': function(e){
								if(e.key == 'enter' || e.key == 'tab')
									(e).stop();
							},
							'keyup': self.filterDirectory.bind(self),
							'paste': self.filterDirectory.bind(self)
						}
					})
				)
			);
		}

		self.cached = {};
	},

	filterDirectory: function(e){
		var self = this,
			value = self.getValue(),
			path_sep = Api.getOption('path_sep'),
			active_selector = 'li:not(.blur):not(.empty)',
			first;

		if(e.key == 'enter' || e.key == 'tab'){
			(e).stop();

			if(!self.dir_list) return;

			first = self.dir_list.getElement(active_selector);
			if(first){
				self.selectDirectory(first.get('data-value'));
			}
		}
		else {

			// New folder
			if(value.substr(-1) == path_sep){
				if(self.current_dir != value)
					self.selectDirectory(value);
			}
			else {
				var pd = self.getParentDir(value);
				if(self.current_dir != pd)
					self.getDirs(pd);

				if(!self.dir_list) return;

				var folder_filter = value.split(path_sep).getLast();
				self.dir_list.getElements('li').each(function(li){
					var valid = li.get('text').substr(0, folder_filter.length).toLowerCase() != folder_filter.toLowerCase();
					li[valid ? 'addClass' : 'removeClass']('blur');
				});

				first = self.dir_list.getElement(active_selector);
				if(first){
					if(!self.dir_list_scroll)
						self.dir_list_scroll = new Fx.Scroll(self.dir_list, {
							'transition': 'quint:in:out'
						});

					self.dir_list_scroll.toElement(first);
				}
			}
		}
	},

	selectDirectory: function(dir){
		var self = this;

		self.input.set('value', dir);

		self.getDirs();
	},

	previousDirectory: function(){
		var self = this;

		self.selectDirectory(self.getParentDir());
	},

	caretAtEnd: function(){
		var self = this;

		self.input.focus();

		if (typeof self.input.selectionStart == "number") {
			self.input.selectionStart = self.input.selectionEnd = self.input.get('value').length;
		} else if (typeof el.createTextRange != "undefined") {
			self.input.focus();
			var range = self.input.createTextRange();
			range.collapse(false);
			range.select();
		}
	},

	showBrowser: function(){
		var self = this;

		// Move caret to back of the input
		if(!self.browser || self.browser && !self.browser.isVisible())
			self.caretAtEnd();

		if(!self.browser){
			self.browser = new Element('div.directory_list').adopt(
				self.pointer = new Element('div.pointer'),
				new Element('div.wrapper').adopt(
					new Element('div.actions').adopt(
						self.back_button = new Element('a.back', {
							'html': '',
							'events': {
								'click': self.previousDirectory.bind(self)
							}
						}),
						new Element('label', {
							'text': 'Hidden folders'
						}).adopt(
							self.show_hidden = new Element('input[type=checkbox]', {
								'events': {
									'change': function(){
										self.getDirs();
									}
								}
							})
						)
					),
					self.dir_list = new Element('ul', {
						'events': {
							'click:relay(li:not(.empty))': function(e, el){
								(e).preventDefault();
								self.selectDirectory(el.get('data-value'));
							},
							'mousewheel': function(e){
								(e).stopPropagation();
							}
						}
					}),
					new Element('div.actions').adopt(
						new Element('a.clear.button', {
							'text': 'Clear',
							'events': {
								'click': function(e){
									self.input.set('value', '');
									self.hideBrowser(e, true);
								}
							}
						}),
						new Element('a.cancel', {
							'text': 'Cancel',
							'events': {
								'click': self.hideBrowser.bind(self)
							}
						}),
						new Element('span', {
							'text': 'or'
						}),
						self.save_button = new Element('a.button.save', {
							'text': 'Save',
							'events': {
								'click': function(e){
									self.hideBrowser(e, true);
								}
							}
						})
					)
				)
			).inject(self.directory_inlay, 'before');
		}

		self.initial_directory = self.input.get('value');

		self.getDirs();
		self.browser.show();
		self.el.addEvent('outerClick', self.hideBrowser.bind(self));
	},

	hideBrowser: function(e, save){
		var self = this;
		(e).preventDefault();

		if(save)
			self.save();
		else
			self.input.set('value', self.initial_directory);

		self.browser.hide();
		self.el.removeEvents('outerClick');

	},

	fillBrowser: function(json){
		var self = this,
			v = self.getValue();

		self.data = json;

		var previous_dir = json.parent;

		if(v === '')
			self.input.set('value', json.home);

		if(self.back_button){
			if(previous_dir.length >= 1 && !json.is_root){

				var prev_dirname = self.getCurrentDirname(previous_dir);
				if(previous_dir == json.home)
					prev_dirname = 'Home Folder';
				else if(previous_dir == '/' && json.platform == 'nt')
					prev_dirname = 'Computer';

				self.back_button.set('data-value', previous_dir);
				self.back_button.set('html', '&laquo; ' + prev_dirname);
				self.back_button.show();
			}
			else {
				self.back_button.hide();
			}
		}

		if(self.use_cache)
			if(!json)
				json = self.cached[v];
			else
				self.cached[v] = json;

		if(!self.dir_list) return;

		self.dir_list.empty();
		if(json.dirs.length > 0)
			json.dirs.each(function(dir){
				new Element('li', {
					'data-value': dir,
					'text': self.getCurrentDirname(dir)
				}).inject(self.dir_list);
			});
		else
			new Element('li.empty', {
				'text': 'Selected folder is empty'
			}).inject(self.dir_list);

		//fix for webkit type browsers to refresh the dom for the file browser
		//http://stackoverflow.com/questions/3485365/how-can-i-force-webkit-to-redraw-repaint-to-propagate-style-changes
		self.dir_list.setStyle('webkitTransform', 'scale(1)');
		self.caretAtEnd();
	},

	getDirs: function(dir){
		var self = this,
			c = dir || self.getValue();

		if(self.cached[c] && self.use_cache){
			self.fillBrowser();
		}
		else {
			Api.request('directory.list', {
				'data': {
					'path': c,
					'show_hidden': self.show_hidden ? +self.show_hidden.checked : 0
				},
				'onComplete': function(json){
					self.current_dir = c;
					self.fillBrowser(json);
				}
			});
		}
	},

	getParentDir: function(dir){
		var self = this;

		if(!dir && self.data && self.data.parent)
			return self.data.parent;

		var v = dir || self.getValue();
		var sep = Api.getOption('path_sep');
		var dirs = v.split(sep);
		if(dirs.pop() === '')
			dirs.pop();

		return dirs.join(sep) + sep;
	},

	getCurrentDirname: function(dir){
		var dir_split = dir.split(Api.getOption('path_sep'));

		return dir_split[dir_split.length-2] || Api.getOption('path_sep');
	},

	getValue: function(){
		var self = this;
		return self.input.get('value');
	}
});



Option.Directories = new Class({

	Extends: Option.String,

	directories: [],

	afterInject: function(){
		var self = this;

		self.el.setStyle('display', 'none');

		self.directories = [];

		self.getSettingValue().each(function(value){
			self.addDirectory(value);
		});

		self.addDirectory();

	},

	addDirectory: function(value){
		var self = this;

		var has_empty = false;
		self.directories.each(function(dir){
			if(!dir.getValue())
				has_empty = true;
		});
		if(has_empty) return;

		var dir = new Option.Directory(self.section, self.name, value || '', self.options);

		var parent = self.el.getParent('fieldset');
		var dirs = parent.getElements('.multi_directory');
		if(dirs.length === 0)
			$(dir).inject(parent);
		else
			$(dir).inject(dirs.getLast(), 'after');

		// TODO : Replace some properties
		dir.save = self.saveItems.bind(self);
		$(dir).getElement('label').set('text', 'Movie Folder');
		$(dir).getElement('.formHint').destroy();
		$(dir).addClass('multi_directory');

		if(!value)
			$(dir).addClass('is_empty');

		// Add remove button
		new Element('a.icon-delete.delete', {
			'events': {
				'click': self.delItem.bind(self, dir)
			}
		}).inject(dir);

		self.directories.include(dir);

	},

	delItem: function(dir){
		var self = this;
		self.directories.erase(dir);

		$(dir).destroy();

		self.saveItems();
		self.addDirectory();
	},

	saveItems: function(){
		var self = this;

		var dirs = [];
		self.directories.each(function(dir){
			if(dir.getValue()){
				$(dir).removeClass('is_empty');
				dirs.include(dir.getValue());
			}
			else
				$(dir).addClass('is_empty');
		});

		self.input.set('value', JSON.encode(dirs) );
		self.input.fireEvent('change');

		self.addDirectory();

	}
});

Option.Choice = new Class({
	Extends: Option.String,
	klass: 'choice',

	afterInject: function(){
		var self = this;

		var wrapper = new Element('div.select_wrapper.icon-dropdown').grab(
			self.select = new Element('select.select', {
				'events': {
					'change': self.addSelection.bind(self)
				}
			}).grab(
				new Element('option[text=Add option]')
			)
		);

		var o = self.options.options;
		Object.each(o.choices, function(label, choice){
			new Element('option', {
				'text': label,
				'value': o.pre + choice + o.post
			}).inject(self.select);
		});

		wrapper.inject(self.input, 'after');

	},

	addSelection: function(){
		var self = this;
		self.input.set('value', self.input.get('value') + self.select.get('value'));
		self.input.fireEvent('change');
	}

});

Option.Combined = new Class({

	Extends: Option.String,

	afterInject: function(){
		var self = this;

		self.fieldset = self.input.getParent('fieldset');
		self.combined_list = new Element('div.combined_table').inject(self.fieldset.getElement('h2'), 'after');
		self.values = {};
		self.inputs = {};
		self.items = [];
		self.labels = {};
		self.descriptions = {};

		self.options.combine.each(function(name){

			self.inputs[name] = self.fieldset.getElement('input[name='+self.section+'['+name+']]');
			var values = self.inputs[name].get('value').split(',');

			values.each(function(value, nr){
				if(!self.values[nr]) self.values[nr] = {};
				self.values[nr][name] = value.trim();
			});

			self.inputs[name].getParent('.ctrlHolder').setStyle('display', 'none');
			self.inputs[name].addEvent('change', self.addEmpty.bind(self));

		});

		var head = new Element('div.head').inject(self.combined_list);

		Object.each(self.inputs, function(input, name){
			var _in = input.getNext();
			self.labels[name] = input.getPrevious().get('text');
			self.descriptions[name] = _in ? _in.get('text') : '';

			new Element('abbr', {
				'class': name,
				'text': self.labels[name],
				'title': self.descriptions[name]
			}).inject(head);
		});


		Object.each(self.values, function(item){
			self.createItem(item);
		});

		self.addEmpty();

	},

	add_empty_timeout: 0,
	addEmpty: function(){
		var self = this;

		if(self.add_empty_timeout) clearRequestTimeout(self.add_empty_timeout);

		var has_empty = 0;
		self.items.each(function(ctrl_holder){
			var empty_count = 0;
			self.options.combine.each(function(name){
				var input = ctrl_holder.getElement('input.' + name);
				if(input.get('value') === '' || input.get('type') == 'checkbox')
					empty_count++;
			});
			has_empty += (empty_count == self.options.combine.length) ? 1 : 0;
			ctrl_holder[(empty_count == self.options.combine.length) ? 'addClass' : 'removeClass']('is_empty');
		});
		if(has_empty > 0) return;

		self.add_empty_timeout = requestTimeout(function(){
			self.createItem({'use': true});
		}, 10);
	},

	createItem: function(values){
		var self = this;

		var item = new Element('div.ctrlHolder').inject(self.combined_list),
			value_count = 0,
			value_empty = 0;

		self.options.combine.each(function(name){
			var value = values[name] || '';

			if(name.indexOf('use') != -1){
				var checkbox = new Element('input[type=checkbox].'+name, {
					'checked': +value,
					'events': {
						'click': self.saveCombined.bind(self),
						'change': self.saveCombined.bind(self)
					}
				}).inject(item);
			}
			else {
				value_count++;
				new Element('input[type=text].'+name, {
					'value': value,
					'placeholder': self.labels[name] || name,
					'events': {
						'keyup': self.saveCombined.bind(self),
						'change': self.saveCombined.bind(self)
					}
				}).inject(item);

				if(!value)
					value_empty++;
			}


		});

		item[value_empty == value_count ? 'addClass' : 'removeClass']('is_empty');

		new Element('a.icon-cancel.delete', {
			'events': {
				'click': self.deleteCombinedItem.bind(self)
			}
		}).inject(item);

		self.items.include(item);


	},

	saveCombined: function(){
		var self = this,
			temp = {};

		self.items.each(function(item, nr){
			self.options.combine.each(function(name){
				var input = item.getElement('input.'+name);
				if(item.hasClass('is_empty')) return;

				if(!temp[name]) temp[name] = [];
				temp[name][nr] = input.get('type') == 'checkbox' ? +input.get('checked') : input.get('value').trim();

			});
		});

		self.options.combine.each(function(name){
			self.inputs[name].set('value', (temp[name] || []).join(','));
			self.inputs[name].fireEvent('change');
		});

		self.addEmpty();

	},

	deleteCombinedItem: function(e){
		var self = this;
		(e).preventDefault();

		var item = e.target.getParent();

		self.items.erase(item);
		item.destroy();

		self.saveCombined();
	}

});

var createTooltip = function(description){

	var tip = new Element('div.tooltip', {
			'events': {
				'mouseenter': function(){
					tip.addClass('shown');
				},
				'mouseleave': function(){
					tip.removeClass('shown');
				}
			}
		}).adopt(
			new Element('a.icon-info.info'),
			new Element('div.tip', {
				'html': description
			})
		);

	return tip;
};
