// Logs views (board #109): Classic (the old look) / Lines / Problems. Settings -> Screens -> Logs, or the switch at the
// top right. Lines is CSS over the same log lines (select lines -> Report issue still works); Problems asks
// logging.problems for the last 24 h of errors and warnings, one card per failure with how often it happened.
var LogViewsStyle = [
	'.page.log.lv{--line:#e2e2e2;--muted:#666;--soft:#efefef;--accent:#ac0000;--warn:#b26a00}',
	'.dark .page.log.lv{--line:#404040;--muted:#aaa;--soft:#333;--accent:#f85c22;--warn:#f0b04a}',
	'.page.log .lv-top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;padding:16px 24px 12px}',
	'.page.log .lv-top h1{font-size:30px;font-weight:300;margin:0 6px 0 0}',
	'.page.log .lv-btn{border:1px solid var(--accent);color:var(--accent);background:transparent;border-radius:3px;padding:6px 12px;font:inherit;font-size:13px;cursor:pointer;white-space:nowrap}',
	'.page.log .lv-seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;overflow:hidden;font-size:12.5px;margin-left:auto;flex:none}',
	'.page.log .lv-seg button{border:0;background:transparent;color:inherit;opacity:.75;font:inherit;padding:6px 11px;cursor:pointer;white-space:nowrap}',
	'.page.log .lv-seg button.on{background:var(--accent);color:#fff;opacity:1}',
	'.page.log .lv-bar,.page.log .lv-problems{display:none}',
	'.page.log .container .time .time_type .lv-type{display:inline;padding:0}',
	'.page.log.lv-v-classic .lv-top{display:none}',
	'.page.log.lv-v-classic .navigation .lv-seg{margin:0 0 0 16px;font-size:12px}',
	// Lines
	'.page.log.lv.lv-v-lines .navigation{display:none}',
	'.page.log.lv.lv-v-lines .lv-bar{display:flex;align-items:center;gap:6px;flex-wrap:wrap;padding:4px 24px 8px;border-top:1px solid var(--line)}',
	'.page.log .lv-bar .lv-chip{border:1px solid var(--line);background:transparent;color:inherit;border-radius:14px;padding:4px 11px;font:inherit;font-size:12.5px;cursor:pointer}',
	'.page.log .lv-bar .lv-chip.on{background:var(--accent);border-color:var(--accent);color:#fff}',
	'.page.log .lv-bar select{font-size:13px;background:inherit;color:inherit;border:1px solid var(--line);border-radius:3px;padding:2px 3px;margin-left:4px}',
	'.page.log.lv.lv-v-lines .container{padding:0 24px 24px;line-height:1.45}',
	'.page.log.lv.lv-v-lines .container .time{font-size:13px;padding:5px 0;border-top:0;border-bottom:1px solid var(--line);font-family:Menlo,Monaco,Consolas,monospace}',
	'.page.log.lv.lv-v-lines .container .time span{padding:0}',
	'.page.log.lv.lv-v-lines .container .time .time_type{position:static;width:auto;margin-right:6px;opacity:.8}',
	'.page.log.lv.lv-v-lines .container .time .lv-type{font-weight:700}',
	'.page.log.lv.lv-v-lines .container .time .message{display:inline;margin:0;white-space:pre-wrap;word-break:break-word}',
	'.page.log.lv.lv-v-lines .container .error{color:inherit}',
	'.page.log.lv.lv-v-lines .container .error .lv-type{color:var(--accent);opacity:1}',
	'.page.log.lv.lv-v-lines .container .warning .lv-type{color:var(--warn)}',
	// Problems
	'.page.log.lv.lv-v-problems .navigation,.page.log.lv.lv-v-problems .container{display:none}',
	'.page.log.lv.lv-v-problems .lv-problems{display:block;padding:8px 24px 24px;border-top:1px solid var(--line)}',
	'.page.log .lv-card{background:var(--soft);border-left:3px solid var(--accent);border-radius:3px;padding:10px 14px;margin:10px 0 0;display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px}',
	'.page.log .lv-card.warning{border-left-color:var(--warn)}',
	'.page.log .lv-card .lv-main{flex:1;min-width:0}',
	'.page.log .lv-card h3{font-size:15px;font-weight:600;margin:0;word-break:break-word;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}',
	'.page.log .lv-card .lv-head{display:flex;align-items:flex-start;gap:6px}',
	'.page.log .lv-card .lv-count{flex:none;margin-top:2px;font-size:11.5px;font-weight:700;color:var(--accent);background:rgba(172,0,0,.08);padding:1px 6px;border-radius:3px;vertical-align:2px}',
	'.page.log .lv-card.warning .lv-count{color:var(--warn)}',
	'.page.log .lv-card .lv-sub{font-size:12.5px;color:var(--muted);margin-top:2px;word-break:break-word}',
	'.page.log .lv-card .lv-show{border:1px solid var(--line);background:inherit;color:inherit;border-radius:3px;padding:6px 10px;font:inherit;font-size:13px;cursor:pointer;flex:none}',
	'.page.log .lv-card .lv-lines{display:none;flex-basis:100%;margin:6px 0 0;font:12px/1.45 Menlo,Monaco,Consolas,monospace;white-space:pre-wrap;word-break:break-word;max-height:320px;overflow:auto}',
	'.page.log .lv-card.open .lv-lines{display:block}',
	'.page.log .lv-note{font-size:13px;color:var(--muted);margin-top:14px}',
	'@media (max-width:600px){',
	'.page.log .lv-top{padding:12px 12px 8px;gap:8px}',
	'.page.log .lv-top h1{font-size:24px}',
	'.page.log .lv-seg{font-size:12px}',
	'.page.log .lv-seg button{padding:5px 7px}',
	'.page.log.lv.lv-v-lines .lv-bar,.page.log.lv.lv-v-problems .lv-problems{padding-left:12px;padding-right:12px}',
	'.page.log.lv.lv-v-lines .container{padding:0 12px 24px}',
	'.page.log .lv-card .lv-show{flex-basis:100%}',
	'}'
].join('');

Page.Log = new Class({

	Extends: PageBase,

	disable_pointer_onscroll: false,
	order: 60,
	name: 'log',
	title: 'Show recent logs.',
	has_tab: false,

	navigation: null,
	log_items: [],
	report_text: '### Steps to reproduce:\n'+
				'1. ..\n'+
				'2. ..\n'+
				'\n'+
				'### Information:\n'+
				'Movie(s) I have this with: ...\n'+
				'Quality of the movie being searched: ...\n'+
				'Providers I use: ...\n'+
				'Version of CouchTomato: {version}\n'+
				'Running on: ...\n'+
				'\n'+
				'### Logs:\n'+
				'```\n{issue}```',

	VIEWS: [['lines', '\u2261 Lines'], ['problems', '\u26a0 Problems'], ['classic', '\u27f2 Classic']],
	FILTERS: [['ALL', 'All'], ['ERROR', 'Errors'], ['INFO', 'Info'], ['DEBUG', 'Debug']],

	indexAction: function () {
		var self = this;

		self.createViews();
		self.getLogs(0);
		if(self.view == 'problems') self.getProblems();

	},

	savedView: function(){
		var v = (App.getOption('screens') || {}).logs_view;
		return ['classic', 'lines', 'problems'].indexOf(v) > -1 ? v : 'classic';
	},

	createViews: function(){
		var self = this;
		if(self.top) return;
		if(!$('logviews_style'))
			new Element('style#logviews_style', {'type': 'text/css', 'text': LogViewsStyle}).inject(document.head);

		self.view = self.savedView();
		self.el.addClass('lv');

		self.top = new Element('div.lv-top').adopt(
			new Element('h1', {'text': 'Logs'}),
			self.clear_btn = new Element('button.lv-btn', {'type': 'button', 'text': 'Clear',
				'events': {'click': function(){ self.clearLogs(); }}}),
			new Element('button.lv-btn', {'type': 'button', 'text': 'Report a bug',
				'events': {'click': function(){ self.showReport(self.reportLines()); }}}),
			self.seg = new Element('div.lv-seg')
		).inject(self.content, 'top');
		self.VIEWS.each(function(v){
			new Element('button', {'type': 'button', 'text': v[1], 'data-view': v[0],
				'events': {'click': function(){ self.pickView(v[0], true); }}}).inject(self.seg);
		});

		self.bar = new Element('div.lv-bar').inject(self.top, 'after');
		self.FILTERS.each(function(f){
			new Element('button.lv-chip', {'type': 'button', 'text': f[1], 'data-filter': f[0],
				'events': {'click': function(){ self.setFilter(f[0]); }}}).inject(self.bar);
		});
		self.file_select = new Element('select', {'title': 'Which log file',
			'events': {'change': function(){ self.getLogs(parseInt(this.get('value'))); }}}).inject(self.bar);
		self.markFilter();

		self.problems_el = new Element('div.lv-problems').inject(self.bar, 'after');

		// Settings -> Screens -> Logs changes it too
		App.addEvent('setting.save.screens.logs_view', function(value){ self.pickView(value, false); });

		self.markView();
	},

	pickView: function(view, save){
		var self = this;
		if(['classic', 'lines', 'problems'].indexOf(view) < 0 || self.view == view) return;
		self.view = view;
		self.markView();
		if(view == 'problems') self.getProblems();
		else self.scrollToBottom();

		var screens = App.getOption('screens');
		if(screens) screens.logs_view = view;
		if(save)
			Api.request('settings.save', {'data': {'section': 'screens', 'name': 'logs_view', 'value': view}});
	},

	markView: function(){
		var self = this;
		['classic', 'lines', 'problems'].each(function(v){ self.el.removeClass('lv-v-' + v); });
		self.el.addClass('lv-v-' + self.view);
		self.clear_btn.setStyle('display', self.view == 'problems' ? 'none' : '');
		// Classic keeps the old bar (fixed on top); the switch sits next to its "Logs" title
		var old_title = self.navigation && self.navigation.getElement('h2');
		if(self.view == 'classic' && old_title) self.seg.inject(old_title, 'after');
		else self.seg.inject(self.top);
		self.seg.getElements('button').each(function(b){
			b[b.get('data-view') == self.view ? 'addClass' : 'removeClass']('on');
		});
	},

	setFilter: function(filter){
		var self = this;
		self.content.set('data-filter', filter);
		var old = self.navigation && self.navigation.getElement('select');
		if(old) old.set('value', filter);
		self.markFilter();
		self.scrollToBottom();
	},

	markFilter: function(){
		var self = this,
			filter = self.content.get('data-filter') || 'ALL';
		self.bar.getElements('.lv-chip').each(function(b){
			b[b.get('data-filter') == filter ? 'addClass' : 'removeClass']('on');
		});
	},

	fillFiles: function(total, nr){
		var self = this;
		if(!self.file_select) return;
		self.file_select.empty();
		for(var i = 0; i <= Math.max(total, 0); i++)
			new Element('option', {'value': i, 'text': i === 0 ? 'Latest log' : 'Older log ' + i}).inject(self.file_select);
		self.file_select.set('value', nr);
	},

	clearLogs: function(){
		var self = this;
		Api.request('logging.clear', {
			'onComplete': function () {
				self.getLogs(0);
				if(self.view == 'problems') self.getProblems();
			}
		});
	},

	getProblems: function(){
		var self = this;
		if(!self.problems_el) return;
		if(self.problems_request && self.problems_request.isRunning && self.problems_request.isRunning()) self.problems_request.cancel();
		self.problems_el.empty().adopt(new Element('div.lv-note', {'text': 'Loading problems\u2026'}));
		self.problems_request = Api.request('logging.problems', {
			'data': {'hours': 24},
			'onComplete': function(json){
				self.problems = (json && json.problems) || [];
				self.renderProblems(json && json.hours || 24);
			}
		});
	},

	renderProblems: function(hours){
		var self = this,
			el = self.problems_el.empty();

		self.problems.each(function(p){
			var lines = (p.lines || []).map(function(l){ return l.time + ' ' + l.type + ' ' + l.message; }).join('\n'),
				card;
			card = new Element('div', {'class': 'lv-card' + (p.type == 'WARNING' ? ' warning' : '')}).adopt(
				new Element('div.lv-main').adopt(
					new Element('div.lv-head').adopt(
						new Element('h3', {'text': p.title || p.source}),
						new Element('span.lv-count', {'text': p.count + '\u00d7'})
					),
					new Element('div.lv-sub', {'text': [p.detail, p.source, 'Last: ' + self.ago(p.last_ago)].filter(function(t){ return t; }).join(' \u00b7 ')})
				),
				new Element('button.lv-show', {'type': 'button', 'text': 'Show lines',
					'events': {'click': function(){
						card.toggleClass('open');
						this.set('text', card.hasClass('open') ? 'Hide lines' : 'Show lines');
					}}}),
				new Element('div.lv-lines', {'text': lines})
			).inject(el);
		});

		new Element('div.lv-note', {'text': self.problems.length ?
			'No other problems in the last ' + hours + ' h.' :
			'No errors or warnings in the last ' + hours + ' h.'}).inject(el);
	},

	ago: function(seconds){
		if(seconds < 60) return 'just now';
		if(seconds < 3600) return Math.round(seconds / 60) + ' min ago';
		if(seconds < 86400) return Math.round(seconds / 3600) + ' h ago';
		return Math.round(seconds / 86400) + ' days ago';
	},

	// "Report a bug": the selected lines, else what this view shows (the problems, or the last 30 visible lines)
	reportLines: function(){
		var self = this,
			text = '';
		if(self.view == 'problems'){
			(self.problems || []).each(function(p){
				var last = (p.lines || [])[p.lines.length - 1];
				text += p.count + 'x ' + (last ? last.time + ' ' + last.type + ' ' + last.message : p.title) + '\n';
			});
			return text;
		}
		var nodes = self.log ? self.log.getElements('.highlight') : [];
		if(!nodes.length && self.log)
			nodes = self.log.getElements('.time').filter(function(n){ return n.getStyle('display') != 'none'; }).slice(-30);
		nodes.each(function(node){
			node.getChildren('span').each(function(span){ text += span.get('text') + ' '; });
			text += '\n';
		});
		return text;
	},

	getLogs: function (nr) {
		var self = this;

		if (self.log) self.log.destroy();

		self.log = new Element('div.container.loading', {
			'text': 'loading...',
			'events': {
				'mouseup:relay(.time)': function(e){
					requestTimeout(function(){
						self.showSelectionButton(e);
					}, 100);
				}
			}
		}).inject(self.content);

		if(self.navigation){
			var nav = self.navigation.getElement('.nav');
			nav.getElements('.active').removeClass('active');

			self.navigation.getElements('li')[nr+1].addClass('active');
		}

		if(self.request && self.request.running) self.request.cancel();
		self.request = Api.request('logging.get', {
			'data': {
				'nr': nr
			},
			'onComplete': function (json) {
				self.log.set('text', '');
				self.log_items = self.createLogElements(json.log);
				self.log.adopt(self.log_items);
				self.log.removeClass('loading');
				self.fillFiles(json.total, nr);
				self.scrollToBottom();

				if(!self.navigation){
					self.navigation = new Element('div.navigation').adopt(
						new Element('h2[text=Logs]'),
						new Element('div.hint', {
							'text': 'Select multiple lines & report an issue'
						})
					);

					var nav = new Element('ul.nav', {
						'events': {
							'click:relay(li.select)': function (e, el) {
								self.getLogs(parseInt(el.get('text')) - 1);
							}
						}
					}).inject(self.navigation);

					// Type selection
					new Element('li.filter').grab(
						new Element('select', {
							'events': {
								'change': function () {
									var type_filter = this.getSelected()[0].get('value');
									self.content.set('data-filter', type_filter);
									if(self.bar) self.markFilter();
									self.scrollToBottom();
								}
							}
						}).adopt(
							new Element('option', {'value': 'ALL', 'text': 'Show all logs'}),
							new Element('option', {'value': 'INFO', 'text': 'Show only INFO'}),
							new Element('option', {'value': 'DEBUG', 'text': 'Show only DEBUG'}),
							new Element('option', {'value': 'ERROR', 'text': 'Show only ERROR'})
						)
					).inject(nav);

					// Selections
					for (var i = 0; i <= json.total; i++) {
						new Element('li', {
							'text': i + 1,
							'class': 'select ' + (nr == i ? 'active' : '')
						}).inject(nav);
					}

					// Clear button
					new Element('li.clear', {
						'text': 'clear',
						'events': {
							'click': function () {
								Api.request('logging.clear', {
									'onComplete': function () {
										self.getLogs(0);
									}
								});

							}
						}
					}).inject(nav);

					// Add to page (under the Logs views bar when there is one)
					if(self.problems_el) self.navigation.inject(self.problems_el, 'after');
					else self.navigation.inject(self.content, 'top');
					if(self.seg) self.markView();
				}
			}
		});

	},

	createLogElements: function (logs) {

		var elements = [];

		logs.each(function (log) {
			elements.include(new Element('div', {
				'class': 'time ' + log.type.toLowerCase()
			}).adopt(
				new Element('span.time_type', {
					'text': log.time + ' '
				}).grab(new Element('span.lv-type', {'text': log.type})),
				new Element('span.message', {
					'text': log.message
				})
			));
		});

		return elements;
	},

	scrollToBottom: function () {
		new Fx.Scroll(this.content, {'duration': 0}).toBottom();
	},

	showSelectionButton: function(e){
		var self = this,
			selection = self.getSelected(),
			start_node = selection.anchorNode,
			parent_start = start_node.parentNode.getParent('.time'),
			end_node = selection.focusNode.parentNode.getParent('.time'),
			text = '';

		var remove_button = function(){
			self.log.getElements('.highlight').removeClass('highlight');
			if(self.do_report)
				self.do_report.destroy();
			document.body.removeEvent('click', remove_button);
		};
		remove_button();

		if(parent_start)
			start_node = parent_start;

		var index = {
				'start': self.log_items.indexOf(start_node),
				'end': self.log_items.indexOf(end_node)
			};

		if(index.start > index.end){
			index = {
				'start': index.end,
				'end': index.start
			};
		}

		var nodes = self.log_items.slice(index.start, index.end + 1);

		nodes.each(function(node, nr){
			node.addClass('highlight');
			node.getChildren('span').each(function(span){
				text += self.spaceFill(span.get('text') + ' ', 6);
			});
			text += '\n';
		});

		self.do_report = new Element('a.do_report.button', {
			'text': 'Report issue',
			'styles': {
				'top': e.page.y,
				'left': e.page.x
			},
			'events': {
				'click': function(e){
					(e).stop();

					self.showReport(text);
				}
			}
		}).inject(document.body);

		requestTimeout(function(){
			document.body.addEvent('click', remove_button);
		}, 0);

	},

	showReport: function(text){
		var self = this,
			version = Updater.getInfo(),
			body = self.report_text
				.replace('{issue}', text)
				.replace('{version}', version ? version.version.repr : '...'),
			textarea;

		var overlay = new Element('div.mask.report_popup', {
			'method': 'post',
			'events': {
				'click': function(e){
					overlay.destroy();
				}
			}
		}).grab(
			new Element('div.bug', {
				'events': {
					'click': function(e){
						(e).stopPropagation();
					}
				}
			}).adopt(
				new Element('h1', {
					'text': 'Report a bug'
				}),
				new Element('span').adopt(
					new Element('span', {
						'text': 'Search '
					}),
					new Element('a.button', {
						'target': '_blank',
						'text': 'the open issues',
						'href': 'https://github.com/CouchTomatoes/CouchTomatoServer/issues'
					}),
					new Element('span', {
						'html': ' before posting, then copy the text below and <strong>FILL IN</strong> the dots.'
					})
				),
				textarea = new Element('textarea', {
					'text': body
				}),
				new Element('a.button', {
					'target': '_blank',
					'text': 'Create a new issue on GitHub with the text above',
					'href': 'https://github.com/CouchTomatoes/CouchTomatoServer/issues/new',
					'events': {
						'click': function(e){
							(e).stop();

							var body = textarea.get('value'),
								bdy = '?body=' + (body.length < 2000 ? encodeURIComponent(body) : 'Paste the text here'),
								win = window.open(e.target.get('href') + bdy, '_blank');
							win.focus();
						}
					}
				})
			)
		);

		overlay.inject(document.body);
	},

	getSelected: function(){
		if (window.getSelection)
			return window.getSelection();
		else if (document.getSelection)
			return document.getSelection();
		else {
			var selection = document.selection && document.selection.createRange();
			if (selection.text)
				return selection.text;
		}
		return false;

	},

	spaceFill: function( number, width ){
		if ( number.toString().length >= width )
			return number;
		return ( new Array( width ).join( ' ' ) + number.toString() ).substr( -width );
	}

});
