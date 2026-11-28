// Search results page (board #107): /search/q/<words>. Posters / List / Classic (Settings -> Screens, or the switch
// at the top right). Opened by "View all N results" under the Add-a-movie search box. One `search` request feeds all
// three views: Classic hands the same answer to an old-style BlockSearch (BlockSearch.fill), so switching never
// searches again. No menu tab: the menu keeps Home lit, as in the mock.

var SearchResultsStyle = [
	'.sr{--line:#e2e2e2;--muted:#666;--soft:#f4f4f4;--accent:#ac0000;--ok:#1e7d32;--okbg:#dff3e1;padding:16px 24px 40px;color:#000;max-width:1180px}',
	'.dark .sr{--line:#404040;--muted:#aaa;--soft:#383838;--accent:#f85c22;--ok:#7fd38a;--okbg:#1f3a23;color:#fff}',
	'.sr .sr-top{display:flex;align-items:center;gap:12px;margin:4px 0 16px}',
	'.sr h1{font-size:30px;font-weight:300;margin:0;flex:1}',
	'.sr .sr-count{display:none;font-size:12.5px;color:var(--muted);flex:1}',
	'.sr .sr-seg{display:inline-flex;border:1px solid var(--line);border-radius:4px;overflow:hidden;font-size:12.5px}',
	'.sr .sr-seg button{border:0;background:transparent;color:inherit;opacity:.75;font:inherit;padding:6px 11px;cursor:pointer;white-space:nowrap}',
	'.sr .sr-seg button.on{background:var(--accent);color:#fff;opacity:1}',
	'.sr .sr-bar{display:flex;gap:8px;align-items:stretch;margin-bottom:12px}',
	'.sr .sr-q{flex:1;min-width:0;font-size:16px;padding:10px 12px;border:1px solid var(--line);border-radius:3px 0 0 3px;background:inherit;color:inherit}',
	'.sr .sr-go{border:0;background:var(--accent);color:#fff;width:42px;margin-left:-8px;border-radius:0 3px 3px 0;cursor:pointer;font-size:16px}',
	'.sr .sr-sort{align-self:center;font-size:13px;max-width:130px}',
	'.sr .sr-line{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:14px}',
	'.sr .sr-for{font-size:13px;font-weight:600;flex:1;min-width:160px}',
	'.sr .sr-chips{display:flex;gap:6px;flex-wrap:wrap}',
	'.sr .sr-chips button{border:1px solid var(--line);background:transparent;color:inherit;border-radius:14px;padding:4px 11px;font:inherit;font-size:12.5px;cursor:pointer;white-space:nowrap}',
	'.sr .sr-chips button.on{background:var(--accent);border-color:var(--accent);color:#fff}',
	'.sr .sr-msg{padding:24px 0;color:var(--muted)}',
	'.sr a.sr-imdb{color:var(--accent);font-size:13px;white-space:nowrap;text-decoration:none}',
	'.sr .sr-btn{display:inline-block;border:1px solid var(--line);background:transparent;color:inherit;border-radius:3px;padding:4px 9px;font:inherit;font-size:13px;cursor:pointer;white-space:nowrap}',
	'.sr .sr-btn.add{border-color:var(--accent);color:var(--accent)}',
	'.sr .sr-btn.go{background:var(--accent);border-color:var(--accent);color:#fff}',
	'.sr .sr-btn.busy{opacity:.5;pointer-events:none}',
	'.sr .sr-st{font-size:12.5px;color:var(--muted)}',
	'.sr .sr-st.lib{color:var(--ok)}',
	'.sr .sr-fail{font-size:12px;color:var(--accent)}',
	'.sr select{font-size:13px;max-width:100%;background:inherit;color:inherit;border:1px solid var(--line);border-radius:3px;padding:2px 3px}',
	// Posters
	'.sr .sr-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:22px 16px}',
	'.sr .sr-card{display:flex;flex-direction:column;gap:3px;padding:4px;border:2px solid transparent;border-radius:5px;min-width:0}',
	'.sr .sr-card.open{border-color:var(--accent)}',
	'.sr .sr-poster{position:relative;aspect-ratio:2/3;background:var(--soft);border-radius:3px;overflow:hidden;margin-bottom:5px}',
	'.sr .sr-poster img{width:100%;height:100%;object-fit:cover;display:block}',
	'.sr .sr-poster .sr-noimg{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;padding:8px;text-align:center;font-size:13px;color:var(--muted)}',
	'.sr .sr-score{position:absolute;top:6px;right:6px;background:rgba(0,0,0,.78);color:#fff;font-size:11.5px;font-weight:700;padding:1px 5px;border-radius:3px}',
	'.sr .sr-pill{position:absolute;top:6px;left:6px;background:rgba(255,255,255,.92);color:#333;font-size:11.5px;font-weight:600;padding:1px 6px;border-radius:3px}',
	'.sr .sr-pill.lib{color:var(--ok)}',
	'.sr .sr-card h3{font-size:13.5px;font-weight:600;margin:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}',
	'.sr .sr-meta{font-size:12.5px;color:var(--muted)}',
	'.sr .sr-acts{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:4px;flex-wrap:wrap}',
	'.sr .sr-opts{display:none;flex-direction:column;gap:5px;margin-top:4px}',
	'.sr .sr-card.open .sr-opts{display:flex}',
	'.sr .sr-card.open .sr-acts .add{display:none}',
	// List
	'.sr .sr-rows > div{display:flex;gap:14px;padding:12px 0;border-bottom:1px solid var(--line);align-items:flex-start}',
	'.sr .sr-rows .sr-thumb{width:60px;flex:none;aspect-ratio:2/3;background:var(--soft);border-radius:2px;overflow:hidden}',
	'.sr .sr-rows .sr-thumb img{width:100%;height:100%;object-fit:cover;display:block}',
	'.sr .sr-rows .sr-main{flex:1;min-width:0}',
	'.sr .sr-rows .sr-name{font-size:15px;font-weight:600}',
	'.sr .sr-rows .sr-name .sr-yr{font-weight:400;color:var(--muted);margin-left:4px}',
	'.sr .sr-rows .sr-tag{display:inline-block;margin-left:6px;font-size:11.5px;font-weight:600;padding:1px 6px;border-radius:3px;background:var(--soft);color:var(--muted);vertical-align:2px}',
	'.sr .sr-rows .sr-tag.lib{background:var(--okbg);color:var(--ok)}',
	'.sr .sr-rows .sr-plot{font-size:13px;margin-top:6px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}',
	'.sr .sr-side .sr-add{display:contents}',
	'.sr .sr-rows .sr-side{display:flex;align-items:center;gap:6px;flex-wrap:wrap;justify-content:flex-end;max-width:52%}',
	// Classic: the old Home search box, laid out as a page
	'.sr.sr-v-classic .sr-bar,.sr.sr-v-classic .sr-line,.sr.sr-v-classic .sr-msg,.sr.sr-v-classic .sr-body{display:none}',
	'.sr.sr-v-classic .sr-count{display:block}',
	'.sr:not(.sr-v-classic) .sr-old{display:none !important}',
	'.sr .sr-old.page{position:relative;display:block;top:auto;left:auto;right:auto;bottom:auto;margin:0 -24px}',
	'.sr .sr-old .search_form{height:auto !important;max-width:none !important;margin:0 !important;padding:16px 24px !important}',
	'.sr .sr-old .search_form .wrapper{position:relative !important;top:0 !important;left:0 !important;right:0 !important;display:flex !important;flex-direction:column;background:transparent !important;box-shadow:none !important}',
	'.sr .sr-old .search_form .wrapper .input{position:relative !important;order:-1;max-width:460px;width:100%;margin:0 auto 16px}',
	'.sr .sr-old .search_form .icon-search{right:calc(50% - 230px) !important;top:16px !important}',
	'.sr .sr-old .search_form .wrapper .results_container{position:static !important;border:0 !important;min-height:0 !important;left:0}',
	'.sr .sr-old .search_form .wrapper .results_container .results{max-height:none !important}',
	'@media (max-width:480px){',
	'.sr{padding:12px 12px 30px}',
	'.sr h1{font-size:22px}',
	'.sr .sr-top{flex-wrap:wrap}',
	'.sr .sr-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:16px 10px}',
	'.sr .sr-rows > div{flex-wrap:wrap}',
	'.sr .sr-side .sr-add{display:contents}',
	'.sr .sr-rows .sr-side{max-width:none;width:100%;justify-content:flex-start}',
	'.sr .sr-old.page{margin:0 -12px}',
	'.sr .sr-old .search_form{padding:12px !important}',
	'.sr .sr-old .search_form .icon-search{right:12px !important;top:12px !important}',
	'}'
].join('');

Page.Search = new Class({

	Extends: PageBase,

	order: 90,
	name: 'search',
	title: 'Search results',
	has_tab: false,  // reached from "View all N results"; the menu keeps Home lit

	VIEWS: [['posters', '▦ Posters'], ['list', '≡ List'], ['classic', '↺ Classic']],
	FILTERS: [['all', 'All'], ['new', 'Not added'], ['wanted', 'In wanted'], ['library', 'In library']],
	SORTS: [['best', 'Best match'], ['new', 'Newest first'], ['old', 'Oldest first'], ['score', 'Highest rated'], ['az', 'Title A–Z']],

	initialize: function(parent, options){
		var self = this;
		self.parent(parent, options);
		// PageBase.open lights the (missing) "search" tab; keep Home lit instead
		self.addEvent('opened', function(){ App.getBlock('navigation').activate('home'); });
	},

	indexAction: function(params){
		this.showQuery(params);
	},

	// /search/q/<words>: Route makes the action "q/<words>" and puts the words in params.q
	defaultAction: function(action, params){
		this.showQuery(params);
	},

	showQuery: function(params){
		var self = this, q = '';
		try { q = decodeURIComponent((params && params.q) || '').trim(); } catch(e){ q = String(params.q || ''); }
		self.build();
		self.q_el.set('value', q);
		if(q != self.q){
			self.q = q;
			self.filter = 'all';
			self.search();
		}
		else
			self.render();
		requestTimeout(function(){ if(self.view != 'classic' && !q) self.q_el.focus(); }, 50);
	},

	savedView: function(){
		var v = (App.getOption('screens') || {}).search_view;
		return ['posters', 'list', 'classic'].indexOf(v) > -1 ? v : 'posters';
	},

	build: function(){
		var self = this;
		if(self.wrap) return;
		if(!$('searchresults_style'))
			new Element('style#searchresults_style', {'type': 'text/css', 'text': SearchResultsStyle}).inject(document.head);

		self.view = self.savedView();
		self.filter = 'all';
		self.sort = 'best';
		self.cache = {};
		self.open_card = null;

		self.wrap = new Element('div.sr').adopt(
			new Element('div.sr-top').adopt(
				new Element('h1', {'text': 'Search results'}),
				self.count_el = new Element('span.sr-count'),
				self.seg = new Element('div.sr-seg')
			),
			new Element('form.sr-bar', {'events': {'submit': function(e){ (e).stop(); self.go(self.q_el.get('value')); }}}).adopt(
				self.q_el = new Element('input.sr-q', {'type': 'text', 'placeholder': 'Search & add a new movie'}),
				new Element('button.sr-go', {'type': 'submit', 'title': 'Search', 'html': '&#128269;'}),
				self.sort_el = new Element('select.sr-sort', {'events': {'change': function(){ self.sort = this.get('value'); self.render(); }}})
			),
			new Element('div.sr-line').adopt(
				self.for_el = new Element('span.sr-for'),
				self.chips = new Element('div.sr-chips')
			),
			self.msg = new Element('div.sr-msg'),
			self.body = new Element('div.sr-body'),
			self.old_wrap = new Element('div.sr-old.page.home.active')
		).inject(self.content);

		self.VIEWS.each(function(v){
			new Element('button', {'type': 'button', 'text': v[1], 'data-view': v[0],
				'events': {'click': function(){ self.pickView(v[0]); }}}).inject(self.seg);
		});
		self.SORTS.each(function(s){
			new Element('option', {'value': s[0], 'text': s[1]}).inject(self.sort_el);
		});
		self.markView();
	},

	go: function(q){
		q = (q || '').trim();
		var url = App.createUrl('search' + (q ? '/q/' + encodeURIComponent(q) : ''));
		if(History.getPath() != url) History.push(url);
		else if(q != this.q){ this.q = q; this.search(); }
	},

	pickView: function(view){
		var self = this;
		if(self.view == view) return;
		self.view = view;
		self.markView();
		self.render();

		// Same setting as Settings -> Screens, so the choice sticks on every browser
		var screens = App.getOption('screens');
		if(screens) screens.search_view = view;
		Api.request('settings.save', {'data': {'section': 'screens', 'name': 'search_view', 'value': view}});
	},

	markView: function(){
		var self = this;
		self.wrap.removeClass('sr-v-posters').removeClass('sr-v-list').removeClass('sr-v-classic').addClass('sr-v-' + self.view);
		self.seg.getElements('button').each(function(b){
			b[b.get('data-view') == self.view ? 'addClass' : 'removeClass']('on');
		});
	},

	search: function(){
		var self = this, q = self.q;
		if(self.request && self.request.isRunning && self.request.isRunning()) self.request.cancel();
		self.json = null;
		if(!q){ self.render(); return; }
		if(self.cache[q]){ self.json = self.cache[q]; self.render(); return; }

		self.loading = true;
		self.render();
		self.request = Api.request('search', {
			'data': {'q': q},
			'onComplete': function(json){
				if(q != self.q) return;
				self.loading = false;
				self.json = self.cache[q] = json || {};
				self.render();
			},
			'onFailure': function(){
				if(q != self.q) return;
				self.loading = false;
				self.json = {'failed': true};
				self.render();
			}
		});
	},

	items: function(){
		var all = [];
		Object.each(this.json || {}, function(list){
			if(typeOf(list) == 'array') list.each(function(m){ if(m && m.type == 'movie') all.push(m); });
		});
		return all;
	},

	state: function(m){
		if(m.in_wanted && m.in_wanted.profile_id) return 'wanted';
		if(m.in_library) return 'library';
		return 'new';
	},

	stateText: function(m){
		var st = this.state(m);
		if(st == 'wanted'){
			var p = Quality.getProfile(m.in_wanted.profile_id);
			return 'In wanted list' + (p ? ': ' + p.get('label') : '');
		}
		if(st == 'library'){
			var q = [];
			(m.in_library.releases || []).each(function(r){ if(r.quality) q.include(r.quality); });
			return 'In library' + (q.length ? ': ' + q.join(', ') : '');
		}
		return '';
	},

	movieTitle: function(m){
		return (m.titles && m.titles[0]) || m.original_title || 'Unknown';
	},

	runtime: function(m){
		var r = parseInt(m.runtime, 10);
		if(!r) return '';
		return (r >= 60 ? Math.floor(r / 60) + 'h ' : '') + (r % 60 ? (r % 60) + 'm' : '').trim();
	},

	score: function(m){
		return m.tmdb_rating && m.tmdb_rating[0] ? m.tmdb_rating[0].toFixed(1) : '–';
	},

	sorted: function(list){
		var self = this, out = list.slice(0), num = function(v){ return parseFloat(v) || 0; };
		if(self.sort == 'new') out.sort(function(a, b){ return num(b.year) - num(a.year); });
		else if(self.sort == 'old') out.sort(function(a, b){ return (num(a.year) || 9999) - (num(b.year) || 9999); });
		else if(self.sort == 'score') out.sort(function(a, b){ return num(b.tmdb_rating && b.tmdb_rating[0]) - num(a.tmdb_rating && a.tmdb_rating[0]); });
		else if(self.sort == 'az') out.sort(function(a, b){ return self.movieTitle(a).localeCompare(self.movieTitle(b)); });
		return out;
	},

	render: function(){
		var self = this;
		if(!self.wrap) return;
		var all = self.items(), counts = {'all': all.length, 'new': 0, 'wanted': 0, 'library': 0};
		all.each(function(m){ counts[self.state(m)]++; });
		if(self.filter != 'all' && !counts[self.filter]) self.filter = 'all';
		var shown = self.sorted(all.filter(function(m){ return self.filter == 'all' || self.state(m) == self.filter; }));

		self.count_el.set('text', self.json && !self.loading ? all.length + ' result' + (all.length == 1 ? '' : 's') : '');
		self.for_el.set('text', !self.q ? '' : (self.loading ? 'Searching for “' + self.q + '”…' :
			all.length + ' result' + (all.length == 1 ? '' : 's') + ' for “' + self.q + '”'));

		self.chips.empty();
		if(all.length) self.FILTERS.each(function(f){
			new Element('button', {'type': 'button', 'text': f[1] + ' ' + counts[f[0]], 'class': self.filter == f[0] ? 'on' : '',
				'events': {'click': function(){ self.filter = f[0]; self.render(); }}}).inject(self.chips);
		});

		var msg = !self.q ? 'Type a movie name and press Enter.' :
			self.loading ? 'Searching…' :
			(self.json && self.json.failed) ? 'The search failed. Check Settings → Logs, then try again.' :
			!all.length ? 'Nothing found for “' + self.q + '”.' : '';
		self.msg.set('text', msg).setStyle('display', msg ? '' : 'none');

		self.body.empty();
		self.open_card = null;
		if(shown.length && self.view == 'posters')
			self.body.grab(new Element('div.sr-grid').adopt(shown.map(self.card.bind(self))));
		else if(shown.length && self.view == 'list')
			self.body.grab(new Element('div.sr-rows').adopt(shown.map(self.row.bind(self))));

		if(self.view == 'classic') self.renderClassic();
	},

	// Classic: the old CouchPotato result rows, fed the answer we already have
	renderClassic: function(){
		var self = this;
		if(!self.old){
			self.old = new BlockSearch(self, {'animate': false, 'plain': true});
			self.old.hideResults = function(){ self.old.el.addClass('shown'); };  // a page: never folds away
			var fill = self.old.fill;
			self.old.fill = function(q, json){
				fill.call(self.old, q, json);
				self.old.el[q ? 'addClass' : 'removeClass']('filled');
				// typed in the old box: keep the other views on the same answer
				if(q && q != self.q){
					self.q = q;
					self.json = self.cache[q] = json;
					self.q_el.set('value', q);
					History.push(App.createUrl('search/q/' + encodeURIComponent(q)));
				}
				self.count_el.set('text', self.items().length + ' results');
			};
			self.old_wrap.grab(new Element('div.big_search').grab($(self.old)));
		}
		self.old.el.addClass('shown');
		self.old.input.set('value', self.q || '');
		if(self.json && !self.json.failed && self.old.last_q !== self.q){
			self.old.last_q = self.q;
			self.old.cache[self.q] = self.json;
			self.old.fill(self.q, self.json);
		}
		else if(!self.q){
			self.old.results.empty();
			self.old.el.removeClass('filled');
		}
	},

	poster: function(m){
		return m.images && m.images.poster && m.images.poster.length ? m.images.poster[0] : null;
	},

	imdbLink: function(m){
		return m.imdb ? new Element('a.sr-imdb', {'href': 'https://www.imdb.com/title/' + m.imdb + '/', 'target': '_blank',
			'rel': 'noopener noreferrer', 'text': 'IMDB ↗'}) : null;
	},

	card: function(m){
		var self = this, st = self.state(m), img = self.poster(m), el;
		el = new Element('div.sr-card').adopt(
			new Element('div.sr-poster').adopt(
				img ? new Element('img', {'src': img, 'alt': '', 'loading': 'lazy'}) : new Element('div.sr-noimg', {'text': self.movieTitle(m)}),
				st == 'wanted' ? new Element('span.sr-pill', {'text': '★ In wanted'}) :
					(st == 'library' ? new Element('span.sr-pill.lib', {'text': '✓ In library'}) : null),
				new Element('span.sr-score', {'text': self.score(m), 'title': m.tmdb_rating ? 'TMDB score from ' + m.tmdb_rating[1] + ' votes' : 'No score yet'})
			),
			new Element('h3', {'text': self.movieTitle(m), 'title': self.movieTitle(m)}),
			new Element('div.sr-meta', {'text': [m.year, self.runtime(m)].filter(function(x){ return x; }).join(' · ')}),
			st != 'new' ? new Element('div.sr-st' + (st == 'library' ? '.lib' : ''), {'text': self.stateText(m)}) : null
		);
		var acts = new Element('div.sr-acts').inject(el);
		if(st == 'new' && !m.imdb){
			new Element('span.sr-st', {'text': 'No IMDb id, can’t add'}).inject(acts);
		}
		else if(st == 'new'){
			new Element('button.sr-btn.add', {'type': 'button', 'text': '+ Add ▾', 'events': {'click': function(){
				if(self.open_card && self.open_card != el) self.open_card.removeClass('open');
				self.open_card = el.addClass('open');
			}}}).inject(acts);
			var opts = self.addControls(m, el).addClass('sr-opts');
			acts.adopt(self.imdbLink(m));
			opts.inject(el);
		}
		else {
			new Element('button.sr-btn', {'type': 'button', 'text': 'Open ›', 'events': {'click': function(){ self.openMovie(m, this); }}}).inject(acts);
			acts.adopt(self.imdbLink(m));
		}
		return el;
	},

	row: function(m){
		var self = this, st = self.state(m), img = self.poster(m), side;
		var el = new Element('div').adopt(
			new Element('div.sr-thumb').adopt(img ? new Element('img', {'src': img, 'alt': '', 'loading': 'lazy'}) : null),
			new Element('div.sr-main').adopt(
				new Element('div.sr-name').adopt(
					new Element('span', {'text': self.movieTitle(m)}),
					m.year ? new Element('span.sr-yr', {'text': m.year}) : null,
					st != 'new' ? new Element('span.sr-tag' + (st == 'library' ? '.lib' : ''), {'text': self.stateText(m)}) : null
				),
				new Element('div.sr-meta', {'text': '★ ' + self.score(m) + (self.runtime(m) ? ' · ' + self.runtime(m) : '')}),
				m.plot ? new Element('div.sr-plot', {'text': m.plot}) : null
			),
			side = new Element('div.sr-side')
		);
		if(st == 'new' && !m.imdb) new Element('span.sr-st', {'text': 'No IMDb id, can’t add'}).inject(side);
		else if(st == 'new') side.grab(self.addControls(m, el));
		else new Element('button.sr-btn', {'type': 'button', 'text': 'Open ›', 'events': {'click': function(){ self.openMovie(m, this); }}}).inject(side);
		side.adopt(self.imdbLink(m));
		return el;
	},

	// Quality (profile) + category + "+ Add": the same three things the old result row asks
	addControls: function(m, holder){
		var self = this, box = new Element('div.sr-add');
		var profiles = Quality.getActiveProfiles(), cats = window.CategoryList ? CategoryList.getAll() : [];
		var first = window.AddViews ? AddViews.profile() : profiles[0];
		var profile_sel = new Element('select', {'title': 'Quality profile'});
		profiles.each(function(p){
			new Element('option', {'value': p.get('_id'), 'text': p.get('label'), 'selected': first && p.get('_id') == first.get('_id')}).inject(profile_sel);
		});
		var cat_sel = new Element('select', {'title': 'Category'}).grab(new Element('option', {'value': -1, 'text': 'No category'}));
		cats.each(function(c){ new Element('option', {'value': c.data._id, 'text': c.data.label}).inject(cat_sel); });

		var btn = new Element('button.sr-btn.go', {'type': 'button', 'text': '+ Add', 'events': {'click': function(){
			self.add(m, profile_sel.get('value'), cat_sel.get('value'), btn, holder);
		}}});
		box.adopt(profile_sel, cats.length ? cat_sel : null, btn);
		return box;
	},

	add: function(m, profile_id, category_id, btn, holder){
		var self = this;
		if(!profile_id) return;
		btn.addClass('busy').set('text', 'Adding…');
		var failed = function(){
			btn.removeClass('busy').set('text', 'Retry');
			if(!holder.getElement('.sr-fail')) new Element('div.sr-fail', {'text': 'Not added. Check Settings → Logs.'}).inject(holder);
		};
		Api.request('movie.add', {
			'data': {'identifier': m.imdb, 'title': self.movieTitle(m), 'profile_id': profile_id, 'category_id': category_id},
			'onComplete': function(json){
				if(!(json && json.success)) return failed();
				// The cached answer now says "in wanted", so every view (and Classic) shows it without searching again
				m.in_wanted = json.movie || {'profile_id': profile_id};
				if(!m.in_wanted.profile_id) m.in_wanted.profile_id = profile_id;
				if(self.old) self.old.last_q = null;
				self.render();
			},
			'onFailure': failed
		});
	},

	// "Open ›": the movie's details, as Activity opens them (needs the full media doc)
	openMovie: function(m, btn){
		var doc = m.in_wanted && m.in_wanted._id ? m.in_wanted : m.in_library;
		if(!doc || !doc._id) return;
		btn.addClass('busy');
		Api.request('media.get', {
			'data': {'id': doc._id},
			'onComplete': function(json){
				btn.removeClass('busy');
				if(json && json.media) Page.Activity.prototype.openDetails(json.media);
			},
			'onFailure': function(){ btn.removeClass('busy'); }
		});
	}
});
