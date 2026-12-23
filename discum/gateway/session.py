from copy import deepcopy


class Session:
	__slots__ = ['settings_ready', 'settings_ready_supp']

	def __init__(self, input_settings_ready, input_settings_ready_supp):
		self.setSettingsReady(input_settings_ready)
		self.setSettingsReadySupp(input_settings_ready_supp)

	def setSettingsReady(self, data):
		self.settings_ready = deepcopy(dict(data))

	def setSettingsReadySupp(self, data):
		self.settings_ready_supp = deepcopy(dict(data))

	def guild(self, guildID):
		return Guild(self, guildID)

	def DM(self, DMID):
		return DM(self, DMID)

	def relationship(self, userID):
		return Relationship(self, userID)

	def userGuildSetting(self, guildID):
		return UserGuildSetting(self, guildID)

	def read(self): #returns all Session settings
		return [self.settings_ready, self.settings_ready_supp]

	def saveMemory(self): #deletes some unused data
		self.settings_ready['users'] = []
		self.settings_ready_supp['merged_members'] = []
		self.settings_ready_supp['merged_presences']['guilds'] = []

	###***USER***###
	@property
	def user(self):
		return self.settings_ready.get('user', {})

	###***GUILDS***### (general)
	@property
	def guilds(self):
		return self.settings_ready.get('guilds', {})

	@property
	def allGuildIDs(self): #even if you're not in that guild
		return list(self.guilds)

	@property
	def guildIDs(self): #only for guilds that you're in
		return [guildID for guildID in self.guilds if "removed" not in self.guilds[guildID]]

	def setGuildData(self, guildID, guildData):
		self.settings_ready.setdefault('guilds', {})[guildID] = deepcopy(guildData)

	def removeGuildData(self, guildID):
		self.guilds.pop(guildID, None)

	def setDmData(self, channelID, channelData):
		self.settings_ready.setdefault('private_channels', {})
		self.settings_ready['private_channels'][channelID] = deepcopy(channelData)

	def removeDmData(self, channelID):
		self.DMs.pop(channelID, None)

	def setVoiceStateData(self, guildID, voiceStateData):
		self.settings_ready_supp.setdefault('voice_states', {})[guildID] = deepcopy(voiceStateData)

	###***RELATIONSHIPS***### (general)
	@property
	def relationships(self):
		return self.settings_ready.get('relationships', {})
	
	@property
	def relationshipIDs(self):
		return list(self.relationships)

	#friends
	@property
	def friends(self):
		f = {}
		for i in self.relationships: #where i is a user id
			if self.relationships[i]['type'] in ('friend', 1):
				f[i] = self.relationships[i]
		return f
	
	@property
	def friendIDs(self):
		return list(self.friends)

	#blocked	
	@property
	def blocked(self):
		b = {}
		for i in self.relationships: #where i is a user id
			if self.relationships[i]['type'] in ('blocked', 2):
				b[i] = self.relationships[i]
		return b
	
	@property
	def blockedIDs(self):
		return list(self.blocked)
	
	#incoming	
	@property
	def incomingFriendRequests(self):
		ifr = {}
		for i in self.relationships:
			if self.relationships[i]['type'] in ('pending_incoming', 3):
				ifr[i] = self.relationships[i]
		return ifr
	
	@property
	def incomingFriendRequestIDs(self):
		return list(self.incomingFriendRequests)

	#outgoing
	@property
	def outgoingFriendRequests(self):
		ofr = {}
		for i in self.relationships:
			if self.relationships[i]['type'] in ('pending_outgoing', 4):
				ofr[i] = self.relationships[i]
		return ofr
	
	@property
	def outgoingFriendRequestIDs(self):
		return list(self.outgoingFriendRequests)

	#friend merged presences	
	@property
	def onlineFriends(self):
		return self.settings_ready_supp['online_friends']
	
	@property
	def onlineFriendIDs(self):
		return list(self.onlineFriends)
		

	###***DMs***### (general)
	@property
	def DMs(self):
		return self.settings_ready.get('private_channels', {})

	@property
	def DMIDs(self):
		return list(self.DMs)
		

	###***USER SETTINGS***### (general)
	@property
	def userGuildSettings(self):
		return self.settings_ready.get('user_guild_settings', {}) #so uh...this is not only for guilds. It also covers group DMs so uh yea...weird naming
	
	@property
	def userSettings(self):
		return self.settings_ready.get('user_settings', {})
	
	@property
	def optionsForUserSettings(self):
		return list(self.settings_ready.get('user_settings', {}))
		
	def updateUserSettings(self, data):
		self.settings_ready.setdefault('user_settings', {})
		self.settings_ready['user_settings'].update(deepcopy(data))

	###other stuff
	@property
	def analyticsToken(self):
		return self.settings_ready['analytics_token']

	@property
	def connectedAccounts(self):
		return self.settings_ready['connected_accounts']

	@property
	def consents(self):
		return self.settings_ready['consents']

	@property
	def experiments(self):
		return self.settings_ready['experiments']

	@property
	def friendSuggestionCount(self):
		return self.settings_ready['friend_suggestion_count']

	@property
	def guildExperiments(self):
		return self.settings_ready['guild_experiments']

	@property
	def readStates(self):
		return self.settings_ready['read_state'] #another advantage of using websockets instead of requests (see https://github.com/discord/discord-api-docs/issues/13)

	@property
	def geoOrderedRtcRegions(self):
		return self.settings_ready['geo_ordered_rtc_regions']

	@property
	def cachedUsers(self): #idk what these are
		return self.settings_ready['users']

	@property
	def tutorial(self):
		return self.settings_ready['tutorial'] #that tutorial you get when you first make an account


class _SessionView(Session):
	"""A view that follows its owner's cache across READY updates."""

	__slots__ = ['_session']

	def __init__(self, session):
		self._session = session

	@property
	def settings_ready(self):
		return self._session.settings_ready

	@settings_ready.setter
	def settings_ready(self, data):
		self._session.settings_ready = data

	@property
	def settings_ready_supp(self):
		return self._session.settings_ready_supp

	@settings_ready_supp.setter
	def settings_ready_supp(self, data):
		self._session.settings_ready_supp = data


###specific guild
class Guild(_SessionView):
	__slots__ = ['guildID']
	def __init__(self, session, guildID):
		super().__init__(session)
		self.guildID = guildID

	@property
	def data(self):
		return self.guilds[self.guildID]

	def setData(self, newData):
		self.setGuildData(self.guildID, newData)

	def updateData(self, data):
		self.data.update(deepcopy(data))

	@property
	def unavailable(self):
		return 'unavailable' in self.data

	@property
	def hasMembers(self):
		if self.guildID not in self.guilds:
			return False
		return len(self.data['members']) >= 0

	@property
	def members(self):
		return self.data['members']

	@property
	def memberIDs(self):
		return list(self.members)

	def resetMembers(self):
		self.data['members'] = {}

	def updateOneMember(self, userID, userProperties):
		self.members[userID] = deepcopy(userProperties)

	def updateMembers(self, memberdata): #where member data is a dictionary --> {userId: {properties}, ...}
		self.members.update(deepcopy(memberdata))

	@property
	def owner(self):
		return self.data['owner_id'] #returns type int

	@property
	def boostLvl(self):
		return self.data['premium_tier']

	@property
	def emojis(self):
		return self.data['emojis']

	@property
	def emojiIDs(self):
		return list(self.emojis)

	@property
	def banner(self):
		return self.data['banner']

	@property
	def discoverySplash(self): #not sure what this is about, something about server discoverability i guess (https://discord.com/developers/docs/resources/guild)
		return self.data['discovery_splash']

	@property
	def msgNotificationSettings(self): #returns an int, 0=all messages, 1=only mentions (https://discord.com/developers/docs/resources/guild#guild-object-default-message-notification-level)
		return self.data['default_message_notifications']

	@property
	def rulesChannelID(self):
		return self.data['rules_channel_id']

	@property
	def verificationLvl(self): #returns an int, 0-4 (https://discord.com/developers/docs/resources/guild#guild-object-verification-level)
		return self.data['verification_level']

	@property
	def features(self): #returns a list of strings (https://discord.com/developers/docs/resources/guild#guild-object-guild-features)
		return self.data['features']

	@property
	def joinTime(self): #returns when you joined the server, type string
		return self.data['joined_at']

	@property
	def region(self):
		return self.data['region']

	@property
	def applicationID(self): #returns application id of the guild creator if it is bot-created (https://discord.com/developers/docs/resources/guild#guild-object-guild-features)
		return self.data['application_id']

	@property
	def afkChannelID(self): #not sure what this is
		return self.data['afk_channel_id']

	@property
	def icon(self): #https://discord.com/developers/docs/reference#image-formatting
		return self.data['icon']

	@property
	def name(self):
		return self.data['name']

	@property
	def maxVideoChannelUsers(self):
		return self.data['max_video_channel_users']

	@property
	def roles(self): #https://discord.com/developers/docs/topics/permissions#role-object
		return self.data['roles']

	@property
	def publicUpdatesChannelID(self):
		return self.data['public_updates_channel_id']

	@property
	def systemChannelFlags(self): #https://discord.com/developers/docs/resources/guild#guild-object-system-channel-flags
		return self.data['system_channel_flags']

	@property
	def mfaLvl(self): #https://discord.com/developers/docs/resources/guild#guild-object-mfa-level
		return self.data['mfa_level']

	@property
	def afkTimeout(self): #returns type int, unit seconds, https://discord.com/developers/docs/resources/guild
		return self.data['afk_timeout']

	@property
	def hashes(self): #https://github.com/discord/discord-api-docs/issues/1642
		return self.data['guild_hashes']

	@property
	def systemChannelID(self): #returns an int, the id of the channel where guild notices such as welcome messages and boost events are posted
		return self.data['system_channel_id']

	@property
	def lazy(self): #slightly different naming format since it returns a boolean (https://luna.gitlab.io/discord-unofficial-docs/lazy_guilds.html)
		return self.data['lazy']

	@property
	def numBoosts(self): #get number of boosts the server has gotten
		return self.data['premium_subscription_count']

	@property
	def large(self): #slightly different naming format since it returns a boolean, large if more than 250 members
		return self.data['large']

	@property
	def threads(self):
		return self.data['threads']

	@property
	def explicitContentFilter(self): #https://discord.com/developers/docs/resources/guild#guild-object-explicit-content-filter-level
		return self.data['explicit_content_filter']

	@property
	def splashHash(self): #not sure what this is for
		return self.data['splash']

	@property
	def memberCount(self):
		return self.data['member_count']

	@property
	def description(self):
		return self.data['description']

	@property
	def vanityUrlCode(self):
		return self.data['vanity_url_code']

	@property
	def preferredLocale(self):
		return self.data['preferred_locale']

	def updateChannelData(self, channelID, channelData): #can also be used to update categories
		self.channelsAndCategories[channelID].update(deepcopy(channelData))

	def setChannelData(self, channelID, channelData): #can also be used to update categories
		self.channelsAndCategories[channelID] = deepcopy(channelData)

	def removeChannelData(self, channelID):
		self.data['channels'].pop(channelID, None)

	@property
	def channelsAndCategories(self): #returns all categories and all channels, all the data about that, wall of data so it can be a bit overwhelming, useful if you want to check how many channels your server has since discord counts categories as channels
		return self.data['channels']

	@property
	def allChannelAndCategoryIDs(self): #all of them, even ones you've been removed from
		return list(self.channelsAndCategories)

	@property
	def channelAndCategoryIDs(self):
		return [channelID for channelID in self.channelsAndCategories if "removed" not in self.channelsAndCategories[channelID]]

	@property
	def categories(self): #all data about guild categories, can be overwhelming
		all_categories = {}
		for i in self.channelsAndCategories: #https://discord.com/developers/docs/resources/channel#channel-object-channel-types
			if self.channelsAndCategories[i]['type'] in ('guild_category', 4):
				all_categories[i] = self.channelsAndCategories[i]
		return all_categories

	@property
	def categoryIDs(self):
		return list(self.categories)

	def category(self, categoryID):
		return self.categories[categoryID]

	@property
	def channels(self): #all data about all guild channels, can be overwhelming
		all_channels = {}
		for i in self.channelsAndCategories: #https://discord.com/developers/docs/resources/channel#channel-object-channel-types
			if self.channelsAndCategories[i]['type'] not in ('guild_category', 4):
				all_channels[i] = self.channelsAndCategories[i]
		return all_channels

	@property
	def channelIDs(self):
		return list(self.channels)

	def channel(self, channelID):
		return self.channels[channelID]

	@property
	def voiceStates(self): #https://discord.com/developers/docs/resources/voice#voice-state-object
		return self.settings_ready_supp['voice_states'][self.guildID]

	@property
	def me(self): #my roles, nick, etc in a guild
		return self.data['my_data']

	@property
	def applicationCommandCount(self):
		return self.data.get('application_command_count')

	@property
	def maxMembers(self):
		return self.data['max_members']
	
	@property
	def stages(self):
		return self.data['stage_instances']

	@property
	def stickers(self):
		return self.data['stickers']

###specific relationship
class Relationship(_SessionView): #not the same organization as class guild
	__slots__ = ['userID']
	def __init__(self, session, userID):
		super().__init__(session)
		self.userID = userID

	@property
	def data(self): #usernames and discriminators are no longer provided in this data
		return self.settings_ready['relationships'][self.userID]

###specific DM
class DM(_SessionView):
	__slots__ = ['DMID']
	def __init__(self, session, DMID):
		super().__init__(session)
		self.DMID = DMID

	@property
	def data(self):
		return self.settings_ready['private_channels'][self.DMID]

	def updateData(self, data):
		self.data.update(deepcopy(data))

	@property
	def recipients(self): #returns everyone in that DM except you
		return self.data['recipient_ids']

###specific User Guild Settings; keep in mind that user guild settings also includes some group dm notification settings stuff
class UserGuildSetting(_SessionView):
	__slots__ = ['guildID']
	def __init__(self, session, guildID):
		super().__init__(session)
		self.guildID = guildID

	@property
	def data(self):
		for entry in self.userGuildSettings.get('entries', ()):
			if entry['guild_id'] == self.guildID:
				return entry
		return None
