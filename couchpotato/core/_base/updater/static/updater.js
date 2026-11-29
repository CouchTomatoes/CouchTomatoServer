var UpdaterBase = new Class({

	Implements: [Events],

	initialize: function(){
		var self = this;

		App.addEvent('load', self.info.bind(self, 2000));
		App.addEvent('unload', function(){
			if(self.timer)
				clearRequestTimeout(self.timer);
		});
	},

	check: function(onComplete){
		var self = this;

		Api.request('updater.check', {
			'onComplete': function(json){
				if(onComplete)
					onComplete(json);

				if(json.update_available)
					self.doUpdate();
				else {
					App.unBlockPage();
					App.trigger('message', ['No updates available']);
				}
			}
		});

	},

	info: function(timeout){
		var self = this;

		if(self.timer) clearRequestTimeout(self.timer);

		self.timer = requestTimeout(function(){
			Api.request('updater.info', {
				'onComplete': function(json){
					self.json = json;
					self.fireEvent('loaded', [json]);

					if(json.update_version){
						self.createMessage(json);
					}
					else {
						if(self.message)
							self.message.destroy();
					}
				}
			});
		}, (timeout || 0));

	},

	getInfo: function(){
		return this.json;
	},

	createMessage: function(data){
		var self = this;

		if(self.message) return;

		var changelog = 'https://github.com/'+data.repo_name+'/compare/'+data.version.hash+'...'+data.branch;
		if(data.update_version.url)
			changelog = data.update_version.url;
		else if(data.update_version.changelog)
			changelog = data.update_version.changelog + '#' + data.version.hash+'...'+data.update_version.hash;

		self.message = new Element('div.message.update').adopt(
			new Element('span', {
				'text': 'A new version is available'
			}),
			new Element('a', {
				'href': changelog,
				'text': 'see what has changed',
				'target': '_blank'
			})
		);

		// The installed app and Docker can't replace themselves: say how instead of offering a button that can't work
		if(data.can_update === false && data.update_version.url)
			self.message.adopt(
				new Element('span[text=—]'),
				new Element('a', {
					'href': data.update_version.url,
					'text': 'download ' + (data.update_version.version || 'it'),
					'target': '_blank'
				})
			);
		else if(data.can_update === false)
			self.message.adopt(
				new Element('span', {
					'text': '— ' + (data.how_to_update || 'update it the way you installed it')
				})
			);
		else
			self.message.adopt(
				new Element('span[text=or]'),
				new Element('a', {
					'text': 'just update, gogogo!',
					'events': {
						'click': self.doUpdate.bind(self)
					}
				})
			);

		self.message.inject(App.getBlock('footer'));
	},

	doUpdate: function(){
		var self = this;

		App.blockPage('Please wait while CouchTomato is being updated with more awesome stuff.', 'Updating');
		Api.request('updater.update', {
			'onComplete': function(json){
				if(json.success)
					self.updating();
				else
					App.unBlockPage();
			}
		});
	},

	updating: function(){
		requestTimeout(function(){
			App.checkAvailable(1000, function(){
				window.location.reload();
			});
		}, 500);
		if(self.message)
			self.message.destroy();
	}

});

var Updater = new UpdaterBase();
