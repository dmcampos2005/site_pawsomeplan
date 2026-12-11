# Slide content for each guide. Text comes only from the guides in src/content/.
GUIDES = {}

GUIDES["how-to-potty-train-a-puppy"] = dict(topic="PUPPY POTTY TRAINING", slides=[
 dict(t="cover", title="How to potty train a puppy", sub="A simple schedule that actually works."),
 dict(t="text", kicker="THE BIG IDEA", title="Potty training is mostly about timing", body="Puppies don't know the rug is different from the grass. They learn by going in the right place many times, getting rewarded, and having very few chances to get it wrong."),
 dict(t="bars", kicker="HOW LONG CAN THEY HOLD IT?", title="Age in months + 1 = hours", body="AKC rule of thumb. Treat these as upper limits while awake: play, food and water can make a puppy need to go sooner.", data=[(2,3),(3,4),(4,5),(5,6),(6,7)]),
 dict(t="list", kicker="SAVE THIS", title="The 5 rules of potty training", numbered=True, items=[
   ("Go out on a schedule","After waking, meals, play, naps and before bed."),
   ("Use one spot","The smell reminds your puppy why they're there."),
   ("Reward instantly","Treat the second they finish, outside."),
   ("Supervise or confine","In sight, in a pen or resting in a crate."),
   ("Clean well, stay calm","Enzyme cleaner. Never scold.")]),
 dict(t="list", kicker="WATCH FOR THESE", title="Signs your puppy needs to go", items=[
   ("Sniffing the floor",""),("Circling",""),("Suddenly walking away from play",""),("Whining at the door",""),("Heading to an old accident spot","")],
   foot="See one? Calmly take your puppy out right away."),
 dict(t="list", kicker="ACCIDENTS HAPPEN", title="What to do about accidents", items=[
   ("Caught it happening?","Interrupt calmly, go outside, reward if they finish there."),
   ("Found it later?","Just clean it. Your puppy can't link a scolding to the past."),
   ("Keeps happening?","Too much freedom too soon. Shrink the space, add more trips.")]),
 dict(t="list", kicker="HEALTH CHECK", title="When to call your vet", items=[
   ("Pees very often or strains",""),("Accidents right after going outside",""),("Drinks much more than usual",""),("Was doing well, then suddenly regresses","")],
   foot="A urinary infection can look like a training problem."),
 dict(t="cta", title="Get the full schedule", sub="Sample day for a 3-month-old, nights, crates and puppy pads."),
])

GUIDES["how-long-to-potty-train-a-puppy"] = dict(topic="PUPPY POTTY TRAINING", slides=[
 dict(t="cover", title="How long does it take to potty train a puppy?", sub="A realistic timeline, by age."),
 dict(t="text", kicker="THE SHORT ANSWER", title="Many puppies are reliable around 6 months", body="That's if training starts early and stays consistent, according to the AKC's chief veterinarian. Expect frequent accidents at first, steady progress, and the odd setback."),
 dict(t="list", kicker="THE TIMELINE", title="What to expect at each age", items=[
   ("8 to 10 weeks","Little bladder control. Trips out every 1 to 2 hours while awake."),
   ("3 months","Fewer accidents if you stick to the schedule."),
   ("4 to 5 months","Starts asking to go out. Fewer night trips."),
   ("6 months","Reliable most of the time for many puppies."),
   ("6 to 12 months","Occasional slip-ups, especially in new places.")]),
 dict(t="list", kicker="GO FASTER", title="What speeds it up", items=[
   ("A consistent schedule","From the first day home."),("Reward outside, every time","Within a second or two of finishing."),
   ("Tight supervision","Fewer accidents, fewer habits to undo."),("Enzyme cleaner","So old spots don't smell like a toilet."),
   ("One plan for everyone","The whole house follows the same rules.")]),
 dict(t="list", kicker="AVOID THESE", title="What slows it down", items=[
   ("Too much freedom too soon",""),("Punishment","Puppies learn to hide to pee."),("Small breed size","Smaller bladders, more breaks."),
   ("Long gaps without a break","Like a full workday alone."),("Health problems","Like a urinary tract infection.")]),
 dict(t="text", kicker="SETBACKS", title="Regression is normal", body="Moves, new routines or extra freedom after a good week can bring accidents back. Go back a step: shorter gaps, less unsupervised space, lots of rewards outside.", foot="Straining, frequent small pees or blood? Call your vet."),
 dict(t="cta", title="See the full timeline", sub="Plus adult and rescue dogs, and whether a crate makes it faster."),
])

GUIDES["crate-training-a-puppy"] = dict(topic="CRATE TRAINING", slides=[
 dict(t="cover", title="Crate training a puppy", sub="Step by step, so your puppy actually likes it."),
 dict(t="text", kicker="STEP ZERO", title="Choose the right size", body="Your dog should be able to stand up, turn around and lie down. For a puppy, buy a crate for their adult size and use a divider, so they can't pee at one end and sleep at the other."),
 dict(t="list", kicker="THE INTRODUCTION", title="Steps 1 to 4", numbered=True, items=[
   ("Make it inviting","Door open, soft bedding, a toy. Toss treats inside."),
   ("Feed meals in the crate","Move the bowl further back over a few days."),
   ("Close the door briefly","While they eat. Add a few seconds each time."),
   ("Add a cue","Say \"crate\" or \"bed\" as they walk in, then reward.")]),
 dict(t="list", kicker="BUILDING UP", title="Steps 5 to 7", numbered=True, start=5, items=[
   ("Build duration with you nearby","A long-lasting chew. Work up to 10, then 30 minutes."),
   ("Leave the room for short periods","Come back before your puppy gets upset."),
   ("Practice while you're home too","So the crate doesn't only mean being left alone.")],
   foot="Go at your puppy's pace: a day for some, a couple of weeks for others."),
 dict(t="text", kicker="FIRST NIGHTS", title="Crying at night", body="A little crying is normal: your puppy just left their litter. Keep the crate by your bed. If they wake and cry after a few hours, assume it's a potty need: out calmly, then straight back to bed.", foot="Don't open the door while they whine. Wait for a moment of quiet."),
 dict(t="list", kicker="HOW LONG?", title="Daytime crate time (maximum)", items=[
   ("8 to 10 weeks","1 to 2 hours"),("3 months","About 3 to 4 hours"),("4 months","About 4 to 5 hours"),("6 months","About 6 hours, with plenty of exercise")],
   foot="Puppies also need play, training and company."),
 dict(t="list", kicker="AVOID THESE", title="Crate training mistakes", items=[
   ("Using the crate as punishment",""),("Collars with tags on inside the crate",""),("Crating for most of the day",""),
   ("Moving too fast after a good first day",""),("Forcing a panicking dog inside","")]),
 dict(t="cta", title="Read the full crate guide", sub="Where to put it, covers, water and what to do if your dog starts to hate it."),
])

GUIDES["how-to-stop-dog-barking"] = dict(topic="BARKING", slides=[
 dict(t="cover", title="How to stop a dog from barking", sub="Fix the reason, not just the noise."),
 dict(t="list", kicker="STEP 1", title="Keep a barking diary for a week", numbered=True, items=[
   ("When and where does it happen?",""),("Who or what is the target?",""),("What sets it off?","A sound, a person, an animal."),("What does your dog seem to want?","")],
   foot="Most dogs have one or two main types of barking."),
 dict(t="grid", kicker="STEP 2", title="Which type of barking is it?", items=[
   ("Alert","Block the view, call your dog to a treat."),("Fear","Distance plus counterconditioning."),
   ("Attention","Ignore the bark, reward quiet."),("Boredom","More exercise, food puzzles, chews."),
   ("Excitement","Pause the fun until your dog is quiet."),("Frustration","Teach patience in small steps.")]),
 dict(t="text", kicker="STEP 3", title="Stop rewarding the bark", body="Barking keeps going because it works. Even \"Stop!\" or \"No!\" can reward attention barking, because it's still attention.", foot="Frost the lower windows. Turn away, then reward the first seconds of quiet."),
 dict(t="list", kicker="STEP 4", title="Teach something to do instead", numbered=True, items=[
   ("Go to your mat","Practice with a recorded doorbell at low volume first."),
   ("Come to me","Cheerful word, walk to the kitchen, treat."),
   ("Quiet on cue","Wait for a pause, say \"quiet\", reward.")]),
 dict(t="text", kicker="STEP 5", title="A tired, busy dog barks less", body="Add a sniff-heavy walk, a food puzzle at breakfast, a chew in the afternoon and two short training sessions a day."),
 dict(t="text", kicker="DO BARK COLLARS WORK?", title="They don't fix the reason", body="Shock, spray and ultrasonic collars can interrupt barking, but they don't change why your dog barks. For fearful barkers, punishment can make the fear worse."),
 dict(t="cta", title="Get the full barking plan", sub="All six types of barking and when to call a professional."),
])

GUIDES["how-to-stop-puppy-biting"] = dict(topic="PUPPY TRAINING", slides=[
 dict(t="cover", title="How to stop a puppy from biting you", sub="Puppy biting is play. Here's the calm fix."),
 dict(t="text", kicker="WHY PUPPIES BITE", title="It's play, not aggression", body="Puppies explore with their mouths and learn bite pressure from littermates. Biting peaks when a puppy is overtired, overexcited or bored, which is why evenings are often the worst."),
 dict(t="list", kicker="IN THE MOMENT", title="What to do when your puppy bites", numbered=True, items=[
   ("Stop the fun","Go still, hands limp, stop talking."),("Redirect","Offer a tug toy or chew, then play and praise."),
   ("Take a break","Step behind a baby gate for 20 to 30 seconds."),("Check the clock","An escalating puppy usually needs a nap.")]),
 dict(t="text", kicker="TWO STAGES", title="Soft mouth first, then no mouth", body="Lower your tolerance a little each week: from moderately hard mouthing, to only gentle mouthing, until your puppy no longer puts its mouth on you at all."),
 dict(t="list", kicker="PREVENTION", title="A daily routine that prevents biting", items=[
   ("Sleep","Naps in a crate or pen after play and walks."),("Chew outlets","Rotate two or three safe chews."),
   ("Short play sessions","Stop before your puppy gets wild."),("Handling games","Touch paws and ears while feeding treats."),
   ("Training for food","A busy brain bites less.")]),
 dict(t="list", kicker="AVOID THESE", title="What not to do", items=[
   ("Don't hit, hold the mouth or \"bite back\"",""),("Don't yelp if it makes your puppy wilder",""),("Don't play hand-wrestling games","Hands are for petting and feeding.")]),
 dict(t="text", kicker="WHEN DOES IT STOP?", title="Usually by 8 to 10 months", body="Most puppies mouth much less by then, as long as biting never earned attention.", foot="Stiff body, growling over food, or biting when handled? Talk to your vet."),
 dict(t="cta", title="Read the full guide", sub="Feet biting, kids and puppies, and the redirect loop."),
])

GUIDES["reactive-dog-training"] = dict(topic="REACTIVE DOGS", slides=[
 dict(t="cover", title="Reactive dog training", sub="How to calm a dog that lunges and barks on leash."),
 dict(t="text", kicker="WHAT IT IS", title="What is a reactive dog?", body="A dog that overreacts to normal situations other dogs take in stride: other dogs, strangers, bikes, cars. It's usually fear or frustration, and it's not the same as aggression."),
 dict(t="zones", kicker="THE KEY IDEA", title="Train where your dog can still think", body="Distance is your main training tool. Work in the green zone."),
 dict(t="text", kicker="WATCH OUT", title="Trigger stacking", body="A loud truck, then a jogger, then a barking dog. Stress adds up and can cause a big reaction to something small.", foot="Hard morning? Keep the afternoon walk short and quiet."),
 dict(t="list", kicker="STARTER PLAN", title="Four weeks, step by step", items=[
   ("Week 1","Quiet routes, a harness, a trigger diary, an emergency U-turn."),
   ("Week 2","Dog looks at the trigger? \"Yes!\" and a great treat."),
   ("Week 3","Add a job: hand target, sit, or walk away with you."),
   ("Week 4","Move closer only while your dog stays loose and eats.")]),
 dict(t="list", kicker="AVOID THESE", title="What not to do", items=[
   ("Don't force your dog to face fears up close","Flooding usually makes it worse."),
   ("Don't use leash pops or aversive collars","The emotion underneath stays the same."),
   ("No on-leash greetings while training","")]),
 dict(t="cta", title="Read the full guide", sub="How long it takes and when to call a professional."),
])

GUIDES["aggressive-dog-training"] = dict(topic="AGGRESSION", slides=[
 dict(t="cover", title="Aggressive dog training", sub="A safe, step-by-step plan."),
 dict(t="text", kicker="SAFETY FIRST", title="If your dog has bitten or you feel unsafe", body="Separate the dog from the trigger, keep visitors and children away, and book a vet appointment before any training.", foot="A veterinary behaviorist or certified behavior consultant should guide next steps."),
 dict(t="text", kicker="STEP 1", title="Rule out pain", body="Sudden changes, snapping when touched or a \"grumpy\" evening dog can point to pain. Arthritis, ear infections, dental disease and skin problems are common culprits."),
 dict(t="list", kicker="STEP 2", title="Stop the rehearsals this week", items=[
   ("Feed a food guarder alone","Separate room, door closed."),("Pick up guarded toys and chews",""),
   ("Block the street view","Window film for window reactors."),("Use baby gates","Especially when visitors arrive."),
   ("Muzzle train with treats","A comfortable safety tool.")]),
 dict(t="ladder", kicker="STEP 3", title="Learn the warning signs", body="Most bites come after quieter warnings. Spot the early ones and give your dog space."),
 dict(t="text", kicker="NEVER PUNISH A GROWL", title="A growl is information", body="Punish it and the fear stays. Only the warning disappears, which is how dogs end up biting \"out of nowhere\"."),
 dict(t="list", kicker="STEP 4", title="Change the emotion", numbered=True, items=[
   ("List every trigger","Who, where, how close, what your dog did."),("Find the calm distance","Your dog notices, but still takes a treat."),
   ("Trigger appears = great treat","Trigger leaves, treats stop."),("Keep sessions short","End before your dog gets tense.")]),
 dict(t="cta", title="Read the full plan", sub="Types of aggression, replacement skills and who to call."),
])
