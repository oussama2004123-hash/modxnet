"""Original English guides for the public game catalog. No live data or template imports."""
# slug, collection, short label, headline, search description, answer, catalog IDs,
# reading sections (heading, paragraphs, inline reference keys), related guide slugs.
ARTICLES = {}
def add(slug, group, label, title, description, answer, games, sections, related):
    if slug in ARTICLES:
        raise ValueError(slug)
    ARTICLES[slug] = dict(group=group, label=label, title=title, description=description,
        answer=answer, games=games, sections=sections, related=related)

add('beamng-drive-mobile','Driving','BeamNG.drive',
    'Can you play BeamNG.drive on Android or iPhone?',
    'Check what BeamNG supports on phones, choose between your PC and a cloud host, and test steering, crashes and traffic before a long session.',
    'BeamNG does not offer a native Android or iOS edition of BeamNG.drive. The developer identifies cloud play as an option. If you own the game on Steam, you can also send a session from your own PC to your phone.',[0],[
    ('What runs the crash physics?',[
        'The computer running BeamNG handles the car, suspension, collisions and traffic. Your phone shows the video and returns steering and braking inputs. A faster phone can help display that video, but adding RAM to your phone cannot speed up the physics on the host.',
        'If a video shows the game on a phone, look for the moment the player opens it. A Steam library, a cloud queue or a pairing screen tells you where the session starts. A gameplay clip alone says very little about the software installed on that device.'
    ],['beam','beampc']),
    ('Choose the machine before installing anything',[
        'With a gaming PC, launch a stock car on a small map and drive it on the computer first. If it runs smoothly, follow the Steam Link setup below. Check that the same steering axis, brake and vehicle recovery controls work from your phone.',
        'Without a PC, BeamNG’s FAQ names GeForce NOW. Check the current catalog in your region and confirm that it accepts the store where you own the game. An Android package claiming to contain the full PC game is outside the distribution options identified by BeamNG.'
    ],['beam','steam']),
    ('A two-minute steering test',[
        '1. Start in free roam with one unmodified car and no traffic. Use a clear stretch of road. Accelerate gently, make a shallow turn and check how quickly the wheels return to center.',
        '2. Stop beside a sign. Recover the car, then switch cameras. If a command is missing, look up its assignment in the game controls on the PC before changing your network settings.',
        '3. Add a small amount of traffic and repeat the same turn. If both screens now stutter, reduce the simulated load. If the PC stays smooth while the road breaks into blocks on the phone, reduce the stream resolution and repeat the test.'
    ],['controls']),
    ('Can the phone play it away from a network?',[
        'A streamed session needs a working connection to the host. For a trip without that connection, look for a native game whose own store listing and offline behavior you can verify before travelling. The MudRunner guide covers an actual mobile release.'
    ],[])],['steam-link','assetto-corsa-mobile','mudrunner-vs-snowrunner'])

add('euro-truck-simulator-2-mobile','Trucking','Euro Truck Simulator 2',
    'How to play Euro Truck Simulator 2 on a phone',
    'Use the ETS2 demo to check your computer, stream to Android or iPhone and test mirrors, steering and trailer parking with a controller.',
    'For the SCS Software game, the practical phone setup is a computer running Euro Truck Simulator 2 and Steam Link on Android or iPhone. The official Steam listing offers a computer demo. I found no official standalone ETS2 phone app.',[5],[
    ('Try the truck before buying a setup',[
        'Find Euro Truck Simulator 2 on Steam and check that the developer is SCS Software. If you do not already own the game, look for the demo on that page. Install it on the computer and see whether your machine can run the cab view comfortably.',
        'Keep the first test simple. Skip custom trucks, maps and traffic packs. Drive out of a depot on the computer and read both mirrors. A problem that already shows up on the host will follow you to the phone.'
    ],['ets','etsmobile']),
    ('Move the cab to your phone',[
        'Open Steam on the computer. Pair a controller with the phone, install Valve’s Steam Link and choose the computer on the same local network. Once the library appears, open the copy of ETS2 you tested. Leave the computer awake.',
        'Rotate the phone to landscape. Set up steering, accelerator, brake, camera look, indicators, parking brake and a way to pause. If the controller has few spare buttons, prioritize looking left and right over shortcuts you only use while parked.'
    ],['steam','linkand','linkios']),
    ('Check three things in the yard',[
        'Mirrors. Stop with a painted line beside the trailer. Check whether you can tell which side of the line the rear wheels are on. If the text and mirror edges are soft while parked, check the stream resolution and the viewing distance.',
        'Steering. At walking speed, turn slightly and release. If the truck keeps turning, compare the movement on the host screen. Calibrate the input if both screens drift. Investigate streaming delay if only the phone is late.',
        'Reverse. Back slowly into an empty space and alternate between the two mirrors. Try one short delivery only when you can brake and look around without covering the mirrors with your thumbs.'
    ],[]),
    ('Only have a phone?',[
        'Steam Link needs another machine to run ETS2. If you want a driving game that installs locally, MudRunner Mobile has publisher-backed listings on Android and iOS. It focuses on off-road deliveries, so expect a different style of driving from European motorway routes.'
    ],['mud'])],['steam-link','mudrunner-vs-snowrunner','beamng-drive-mobile'])

add('assetto-corsa-mobile','Driving','Assetto Corsa',
    'Assetto Corsa Mobile on iOS and Android',
    'Identify the 2021 iOS game, check an earlier purchase and understand where PC tracks, cars and driving controls belong when streaming to a phone.',
    '505 Games released Assetto Corsa Mobile for iOS in 2021. Current availability depends on your storefront. I could not verify an official Android edition of that release. A PC session on your phone is a separate way to play.',[2],[
    ('Identify the edition in the video',[
        'The original announcement describes a Digital Tales production with 59 licensed cars, nine circuits and six modes. Those details help identify the older mobile release. A video of a community track or a custom car may come from the PC game.',
        'If a friend recommends a specific circuit, ask which edition they used and where they installed the track. Owning the iOS game does not establish that you own a Steam copy or the same add-ons.'
    ],['ac','acpc']),
    ('Already bought the iPhone game?',[
        'Check the App Store using the Apple Account that originally acquired it. Open the account menu, find the list of your apps and search for Assetto Corsa among past purchases. Apple’s redownload instructions describe the current menu names.',
        'An old receipt confirms a purchase. It cannot guarantee that a removed app remains downloadable or that an older build works with your current iOS version. Check the redownload option before removing a working installation.'
    ],['apple','acmobile']),
    ('Testing a PC track on Android or iPhone',[
        'Run the exact car and track combination on your PC. Start with a short practice session and save a controller preset. Connect through Steam Link and confirm the accelerator and brake move independently before leaving the pits.',
        'Do one slow lap with the same car. If small steering corrections are hard to judge, try a physical controller and compare the response with the host monitor. Change one input setting at a time so you can undo the last adjustment.'
    ],['steam'])],['steam-link','beamng-drive-mobile','forza-horizon-5-vs-6'])

add('forza-horizon-5-vs-6','Driving','Forza Horizon 5 and 6',
    'Forza Horizon 5 or 6 on a phone? Check your edition',
    'Match Mexico or Japan to the right Horizon title, check Xbox cloud access and see what you need for a phone session away from home.',
    'Horizon 5 takes place in Mexico and Horizon 6 takes place in Japan. Xbox lists cloud play for both games. Check the exact title, edition and account before planning a session on Android or iPhone.',[3,9],[
    ('Which Horizon are you looking for?',[
        'Choose Horizon 5 for Mexico. Use the Horizon 5 listing to check your edition and any expansions you already own. If a friend shares an event or a tune, confirm that both of you are opening the same numbered game.',
        'Choose Horizon 6 for Japan. It has a separate product listing and support FAQ. Check its available devices and any edition requirements there. Seeing Horizon 5 in your library tells you very little about access to the next game.'
    ],['fh5','fh6','forza']),
    ('Check the phone you actually plan to use',[
        'Sign in to Xbox cloud gaming on that device and look up the exact game. Check whether the service offers a playable session for your account and country. Access terms can change, and a store page on its own does not confirm a playable session.',
        'If you already run a Steam edition on a computer, you can try streaming that installation using Steam Link. Keep its existing profile and game files on the PC. Check the garage and save you see before starting a long championship.'
    ],['fh5stream','fh6stream','cloud','steam']),
    ('Will it work offline?',[
        'Cloud play requires an internet connection throughout the drive. Home streaming requires a connection to the host computer throughout the drive. Saving a shortcut to your phone cannot turn either session into a standalone offline game.',
        'Before a race, try a familiar bend in free driving. Hold a steady line, brake for a landmark and release the steering. If the car responds late, try the same stretch closer to the router before changing your tune.'
    ],[])],['xbox-cloud-gaming','steam-link','the-crew-motorfest'])

add('the-crew-motorfest','Driving','The Crew Motorfest',
    'The Crew Motorfest on a phone with Xbox Cloud Gaming',
    'Check your Motorfest edition, Xbox account and Ubisoft profile before streaming. Use a short playlist test to check controls and save progress.',
    'The Xbox cloud catalog lists The Crew Motorfest. On a supported phone, availability depends on the current service in your region and access to the right edition. A cloud session streams the console game to the phone.',[10],[
    ('Match the listing to your purchase',[
        'Look for Motorfest and the Hawaiian setting. The Crew 2 is a different title. On Xbox, read the edition details before buying an upgrade. The product information distinguishes Xbox One and Xbox Series X|S versions.',
        'Check the store account you used for your purchase, then check the profile signed into the streaming service. If the store offers a purchase when you expected to play, verify both details before paying again.'
    ],['crew']),
    ('What to check at the first sign-in',[
        'For online features, check the Ubisoft and Microsoft account requirements shown for your edition. Confirm the player name you recognize before continuing. If you see an unfamiliar starting garage, stop and check the account association before making changes.',
        'Sign in through the official service, pair a supported controller and open the map. Confirm you can steer, accelerate, brake and switch the camera. These checks are easier outside a timed event.'
    ],['cloud','crew']),
    ('Use a playlist as a connection test',[
        'Choose a short driving activity with familiar handling. Drive one section twice. Blurry roadside signs during movement point to a video-quality problem. Clear signs with delayed turns point to a different problem, such as input delay.',
        'Exit through the game menu and reconnect once. Check that the same profile and recent progress appear. This is a useful short test before relying on a mobile session away from home.'
    ],[])],['xbox-cloud-gaming','forza-horizon-5-vs-6','watch-dogs-2'])

add('mudrunner-vs-snowrunner','Trucking','MudRunner and SnowRunner',
    'MudRunner Mobile or SnowRunner on Android and iPhone?',
    'Find the official MudRunner phone listings, compare SnowRunner streaming and decide which game fits a trip with a phone and no computer.',
    'MudRunner Mobile has official Android and iPhone listings from Focus Entertainment. Saber lists SnowRunner on computers and consoles. If you want SnowRunner itself on a phone, check the streaming options for your account.',[4,12],[
    ('Start with the title on the receipt',[
        'Searches for Spintires Mobile can point to several related names. For the phone release covered here, the title to verify is MudRunner and the publisher in the mobile stores is Focus Entertainment. Check the developer line, device requirements and local price.',
        'The publisher describes sandbox maps and challenge maps. Start with a short challenge to learn the camera and how the truck responds in mud. Keep a longer delivery for when you are comfortable choosing a route.'
    ],['mud','mudandroid','mudapple']),
    ('When SnowRunner is the game you want',[
        'If your goal is to continue a particular SnowRunner campaign, write down the platform and profile that hold your save. Check the current Xbox cloud listing with your account or use the installation on a computer you already own.',
        'Saber documents platform support and progress transfer separately. Check its instructions before changing platforms. A MudRunner purchase does not transfer your SnowRunner garage into the phone game.'
    ],['snow','snowcloud']),
    ('A useful test before a long trip',[
        'For a mobile installation, complete the initial launch and any required content downloads while connected. Close the game normally, switch to airplane mode and reopen a saved challenge. Check that the map loads and you can save and resume. Repeat on the device you will take.',
        'A streamed game needs an ongoing connection to the host or service. If your route has long gaps in coverage, use the result of your local test when deciding what to take.'
    ],[])],['euro-truck-simulator-2-mobile','xbox-cloud-gaming','steam-link'])

add('gta-5-and-gta-6-mobile','Action','GTA V and GTA VI',
    'How can you play GTA V or GTA VI on a phone?',
    'Identify the exact Grand Theft Auto game, check PC and console editions and choose a remote play setup for GTA V or a compatible GTA VI session.',
    'A listing for another Grand Theft Auto game on your phone does not give you GTA V or GTA VI. For GTA V, a PC running a Steam copy is one option. Rockstar lists GTA VI for PS5 and Xbox Series X|S.',[1,7],[
    ('Check the full game name',[
        'Look for the Roman numeral on the title screen and the platform on the purchase receipt. A phone store result for an earlier GTA title or a collection can look familiar even when it is a separate product.',
        'I could not verify a native Android or iPhone release for either of these numbered games. If the first screen asks you to choose your own computer or console, the phone is acting as a remote display.'
    ],['gta5','gta6','gtahelp']),
    ('For GTA V, identify the computer edition',[
        'Rockstar publishes separate PC requirements for Enhanced and Legacy. Launch the edition you actually installed and complete any required sign-in on the computer. Open your usual save and confirm the game accepts a controller there.',
        'For a Steam installation, pair your phone using Steam Link. Start with a short drive and check how easy it is to read the minimap. If you see a launcher screen instead of gameplay, look at the host monitor for a pending prompt before reconnecting.'
    ],['gta5','gtastream','steam']),
    ('For GTA VI, start with the console',[
        'Check the current Rockstar platform list before choosing a setup. The Steam PC instructions above concern GTA V. For a PS5 copy, check whether the game permits Remote Play and whether your current session is eligible before you rely on your phone.',
        'For an Xbox copy, confirm the service and game listing on your own account. A console purchase alone does not establish cloud availability. If your only device is a phone, verify a supported way to launch the exact game before spending money.'
    ],['gta6','psapp','cloud'])],['steam-link','ps-remote-play','watch-dogs-2'])

add('watch-dogs-2','Action','Watch Dogs 2',
    'Watch Dogs 2 on Android or iPhone with cloud play',
    'Check the Watch Dogs 2 edition and your Xbox cloud access, then test map readability, driving and controls on a small screen.',
    'Ubisoft lists Watch Dogs 2 for PC, PS4 and Xbox One. Xbox also has a cloud listing. On a supported phone, start by checking whether that listing offers a playable session to your account.',[8],[
    ('Find the San Francisco game',[
        'Look for Marcus Holloway and the San Francisco Bay Area in the game description. The first Watch Dogs and Watch Dogs Legion have different settings. Make sure your purchase and your cloud listing refer to the same title.',
        'If your receipt comes from a PC store, check where that license can be used. You may need to run the game from the original PC library. Check the service before buying a second copy.'
    ],['watch','watchcloud']),
    ('What to do if you see a store page',[
        'Sign in to the account you normally play with and check the cloud service for your region. Look for an option to start playing. If your account only shows a purchase or upgrade, check its terms and the exact edition shown.',
        'If you already use a PS4, check Sony’s Remote Play requirements for your game and console. Test it on your home network before planning a trip. The console has to remain available for that method.'
    ],['cloud','ps']),
    ('Try reading the map while moving',[
        'Open the in-game map while standing still and choose a nearby intersection. Read the street layout, then close the map and drive the route. Check whether turns on the minimap stay readable while the camera moves.',
        'If the map is sharp when stopped but loses detail at speed, compare a quieter network or a lower stream resolution. If the text is always tiny, try a larger display before increasing video quality.'
    ],[])],['xbox-cloud-gaming','ps-remote-play','gta-5-and-gta-6-mobile'])

add('spider-man-miles-morales','Action','Spider-Man: Miles Morales',
    'How to play Spider-Man: Miles Morales on a phone',
    'Choose between a PS4, PS5 or Steam host for Miles Morales and check swinging controls, timing and save access on Android or iPhone.',
    'PlayStation lists Marvel’s Spider-Man: Miles Morales for PS4, PS5 and PC. A phone can display a compatible session through PS Remote Play or a Steam installation on your computer.',[6],[
    ('Which copy do you own?',[
        'Find the tile that names Miles Morales. Check the platform and edition in your library. Spider-Man Remastered and Spider-Man 2 have their own listings. Confirm that the correct save appears on the host before switching screens.',
        'For a PS4 or PS5 copy, sign in to PS Remote Play using the account on the console. For the Steam PC version, run it successfully on the PC, then pair Steam Link with that computer. Each method depends on its own host.'
    ],['miles','milespc','ps','steam']),
    ('Check swinging and camera control together',[
        'Choose a familiar street and start above a short stretch of rooftops. Check that you can hold the swing control while turning the camera and releasing at the point you expect. Repeat with a physical controller if on-screen inputs overlap your view.',
        'Now try a short sequence of swings at the same height. If a turn starts late on the phone, compare it to the host screen. Delay visible only on the phone is a reason to test the network before changing the camera sensitivity.'
    ],[]),
    ('Before leaving home',[
        'Close the session through the app. Confirm that you can reconnect and load the same save. On PlayStation, also test waking the console from rest mode if that is how you will leave it. A console that has been fully shut down cannot answer a normal Remote Play wake request.'
    ],['ps'])],['ps-remote-play','steam-link','rooftops-and-alleys'])

add('rooftops-and-alleys','Action','Rooftops & Alleys',
    'Testing Rooftops & Alleys on a phone',
    'Check the official platforms for Rooftops & Alleys and compare the timing of a short parkour route when streaming to Android or iPhone.',
    'The publisher lists PC through Steam, PS5, Xbox Series X|S and Nintendo Switch. The Switch edition runs on its own hardware. For a phone, start with a compatible host such as a PC running your Steam copy.',[11],[
    ('Pick a repeatable jump',[
        'Open a solo map and find a low ledge beside a clear ground marking. Start from the same line, use the same camera angle and choose a landing you can repeat on the original screen. Save time trials and multiplayer for later.',
        'Use a physical controller if available. The same controller on both devices makes it easier to tell whether a missed landing comes from the stream or from learning a different layout.'
    ],['roof','roofpc']),
    ('Run a five-jump comparison',[
        '1. On the host, attempt the same jump five times. Record clean landings and whether misses are early or late. If the jump is inconsistent here, choose an easier ledge.',
        '2. Connect the phone through Steam Link. Repeat five attempts from the same mark. Keep graphics, movement settings and the route unchanged.',
        '3. If misses consistently happen late on the phone, retest near the router with the PC on Ethernet. If the timing matches but you cannot see the edge, move the camera or try a larger display.'
    ],['steam','linkand']),
    ('When to try multiplayer',[
        'Once the solo route feels predictable, try a short time trial and then a round of TAG. If trouble starts only with other players, compare another solo run before adjusting your controller. Online play adds a separate connection to consider.'
    ],['roofpc'])],['steam-link','ps-remote-play','spider-man-miles-morales'])

add('steam-link','Setup','Steam Link',
    'Set up Steam Link on Android or iPhone',
    'Pair your phone with a PC running Steam, check controls and isolate stutter, slow inputs or a missing computer on a home network.',
    'Steam Link is a free client from Valve. The computer runs your game and sends sound and video to the phone. Start on the same home network so you can check the computer while you pair the two devices.',[],[
    ('Prepare the computer',[
        '1. Open Steam on the computer you want to use. Start the game, complete any launcher prompts and test the controls. Exit the game and leave Steam running.',
        '2. Look under Steam settings for Remote Play and confirm it is enabled. Connect the computer to the router with Ethernet when possible. On a phone close to the router, Valve recommends the 5 GHz Wi-Fi band.',
        '3. Set the computer to stay awake for the session. A sleeping host may disappear from the list just as you try to reconnect.'
    ],['steam','linkand']),
    ('Pair the phone once',[
        'Get Steam Link from Valve’s listing for your device. Connect a controller to the phone if you plan to use one. Open the app and select the computer you recognize. Complete the pairing prompt on that computer.',
        'Use the connection test if offered, then start playing and choose a game in the Steam library. Check pause, camera, movement and the command that lets you leave the game. Test them before opening a long save.'
    ],['linkand','linkios']),
    ('Find the slow part of the connection',[
        'Computer missing. Confirm Steam is open and the phone is on the same home network. A guest network may keep devices apart. Recheck the host setting and try pairing again from the same room.',
        'Sharp picture, late steering. Compare an input on the computer display and on the phone. If only the phone feels late, try a wired host, move closer to the access point and lower the streaming resolution one step.',
        'Both screens stutter. First test the game directly on the PC. Reduce simulation load or graphics settings there. A stream cannot recover frames that the computer never produced.',
        'Controller works in menus only. Check the game’s own input settings on the host. Test a second game before replacing any hardware.'
    ],['steam']),
    ('Use a test that suits the game',[
        'For driving, steer around a fixed landmark. For a truck, reverse into a bay while checking the side mirrors. For parkour, repeat a jump from a marked spot. Pick a short test you can reproduce after each change.'
    ],[])],['beamng-drive-mobile','euro-truck-simulator-2-mobile','rooftops-and-alleys'])

add('ps-remote-play','Setup','PS Remote Play',
    'Set up PS Remote Play on a phone with PS4 or PS5',
    'Enable the right console settings, pair Android or iPhone and check rest mode, account selection and connection quality before travelling.',
    'PS Remote Play sends a compatible game from your own console to a supported device. You need the console, access to the game and the same PlayStation account on your phone. Test the connection at home before trying it elsewhere.',[],[
    ('Enable your console',[
        'On PS5, open Settings, then System and Remote Play. Enable the feature for the user who will play. Check the user profile on the console if more than one person uses it.',
        'On PS4, find Remote Play Connection Settings and enable the feature. In Account Management, check that this is the primary PS4 for your account. Review Sony’s instructions before changing a shared console’s activation.',
        'Start with the console switched on. Leave the rest-mode test for after a successful first connection, so there is only one variable to check.'
    ],['ps']),
    ('Pair your phone',[
        'Install Sony’s PS Remote Play from the official app page. Sign in with the same account you selected on the console and choose PS5 or PS4. Use your home Wi-Fi for the first session.',
        'Check that the console menu appears and launch a compatible game. Test the screen controls, or pair a supported controller if the game needs several inputs at once. Check the app menu for how to end your session.'
    ],['psapp','ps']),
    ('Test waking the console',[
        'In the console’s power-saving settings, find the features that remain available in rest mode. Allow the console to stay connected to the internet and to be turned on over the network. Put it into rest mode and try connecting once more.',
        'If it connects while on but fails in rest mode, review those two settings first. If it has never connected, confirm the account, Remote Play setting and selected console before adjusting video quality.'
    ],['ps']),
    ('Check both directions',[
        'Sony recommends at least 5 Mbps in each direction and 15 Mbps for a better experience. Check the home connection’s upload speed as well as the phone’s download speed. A fast download at your destination cannot make the console send video any faster.'
    ],['ps'])],['spider-man-miles-morales','gta-5-and-gta-6-mobile','watch-dogs-2'])

add('xbox-cloud-gaming','Setup','Xbox Cloud Gaming',
    'Check Xbox Cloud Gaming access on your phone',
    'Verify your region, game edition, account and controls before paying for a plan or trying to stream an Xbox game to Android or iPhone.',
    'Cloud gaming runs a supported title on a remote server. The device in your hand receives video and sends your controls back. The important checks are service availability, entitlement to the exact game and the controls supported on your device.',[],[
    ('Check your country and device',[
        'Open the supported regions page and look for the cloud gaming service specifically. The availability of the Xbox store or consoles in your country does not automatically establish access to the cloud service.',
        'On the phone you intend to play on, start from the official Xbox cloud page. Follow its current mobile instructions. Check any device or browser requirements before choosing a plan.'
    ],['regions','cloud']),
    ('Read the launch screen',[
        'Sign in to your own Xbox account and find the exact title. Check the edition, especially for games with separate Xbox One and Series X|S products. Then see what action is available on this device.',
        'If you see an option to play, check the terms for that session and whether it needs a controller. If you only see a purchase or subscription, review both the game entitlement and the cloud entitlement. These can vary by title, plan, account and region.',
        'A game leaving a subscription library or a change in region can alter your options. Verify the listing again before renewing a service solely for one game.'
    ],['cloud']),
    ('Do a short control check',[
        'Pair a supported controller unless the title explicitly offers touch controls. On Wi-Fi, try a few camera turns, a menu selection and a short drive. If the image looks sharp but the steering feels late, move closer to the router and repeat the test.',
        'Keep the first session short if you are using metered data. The video stream continues while you play. For a journey without an internet connection, test a locally installed mobile game before leaving.'
    ],['cloud']),
    ('Compare your alternatives',[
        'With a computer already running the game, a home Steam Link session may cover your needs. With only a phone, confirm that the service can start the game before purchasing hardware or an upgrade for it.'
    ],['steam'])],['forza-horizon-5-vs-6','the-crew-motorfest','mudrunner-vs-snowrunner','watch-dogs-2'])
