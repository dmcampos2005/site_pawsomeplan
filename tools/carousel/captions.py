"""Legendas dos carrosséis e parâmetros prontos para o Windsor.

Uso (na raiz do repo, depois de render.py): python3 tools/carousel/captions.py <slug> --out /tmp/carousel
Gera <out>/<slug>/windsor.json com instagram create_carousel_post (caption + image_urls JPG) e
facebook_organic create_multi_photo_post (message + photos), com as URLs da branch social-assets
(social/carousels/<slug>/<slug>-NN.jpg) e UTM utm_campaign=carousel_launch.
Para um guia novo, acrescente a entrada em C: (texto, hashtags). Texto só do guia, inglês dos EUA, sem link de produto.
"""
import glob, json, os, sys
U = "https://pawsomeplan.com/guides/{s}/?utm_source={src}&utm_medium=social&utm_campaign=carousel_launch&utm_content={s}-carousel"
RAW = "https://raw.githubusercontent.com/dmcampos2005/site_pawsomeplan/social-assets/social/carousels/{s}/{f}"
C = {
"how-to-potty-train-a-puppy": ("Potty training is mostly about timing. 🐶\n\nSwipe for the 5 rules, the signs your puppy needs to go, and what to do about accidents. Quick rule of thumb from the AKC: a puppy can hold it for about its age in months plus one, in hours (an upper limit while awake, not a target).\n\nSave this for your next potty break.", "#puppytraining #pottytraining #newpuppy #puppytips #dogtraining #puppylife #housetraining"),
"how-long-to-potty-train-a-puppy": ("When will the accidents stop? 🐾\n\nWith consistent training from day one, many puppies are reliable around six months, according to the AKC's chief veterinarian. Swipe for the timeline by age, what speeds it up and what slows it down.\n\nSetbacks are normal. Go back a step and keep rewarding outside.", "#pottytraining #puppytraining #newpuppy #puppytips #dogtraining #housetrainingpuppy #puppyowner"),
"crate-training-a-puppy": ("A crate only works if your puppy likes it. 🏠\n\nSwipe for the right size, the 7-step introduction, what to do about crying at night, and how long a puppy can stay in a crate during the day.\n\nNever use the crate as punishment.", "#cratetraining #puppytraining #newpuppy #puppytips #dogtraining #puppylife #dogmom"),
"how-to-stop-dog-barking": ("Barking always has a reason. Fix the reason, not just the noise. 🔊\n\nSwipe for the 5 steps: keep a barking diary, find the type of barking, stop rewarding it, teach something else, and meet your dog's needs.\n\nShock and spray collars don't change why your dog barks.", "#dogtraining #dogbarking #dogbehavior #positivereinforcement #dogtips #dogowner #reactivedog"),
"how-to-stop-puppy-biting": ("Arms covered in puppy scratches? You have a normal puppy. 🦷\n\nPuppy biting is play, not aggression. Swipe for what to do the moment your puppy bites, the daily routine that prevents most biting, and when it usually fades (around 8 to 10 months).", "#puppybiting #puppytraining #newpuppy #puppytips #dogtraining #puppylife #teethingpuppy"),
"reactive-dog-training": ("Does your dog lunge and bark on leash? You're not alone, and your dog isn't \"bad\". 🐕\n\nSwipe for the key idea (distance and threshold), trigger stacking, and a simple four-week starter plan.\n\nTrain where your dog can still think.", "#reactivedog #reactivedogtraining #dogtraining #leashreactivity #dogbehavior #positivereinforcement #dogtips"),
"aggressive-dog-training": ("Growling, snapping or biting? Safety first, then find the cause. ⚠️\n\nSwipe for a safe, step-by-step plan: rule out pain, stop the rehearsals, learn the warning signs, and change the emotion behind the behavior.\n\nIf your dog has bitten, talk to your vet and a qualified behavior professional before training.", "#dogaggression #dogbehavior #dogtraining #reactivedog #positivereinforcement #dogtips #dogowner"),
}


def build(slug, out):
    txt, tags = C[slug]
    ig = f"{txt}\n\nFree full guide: link in bio 👉 @pawsomeplan\n\n{tags}"
    fb = f"{txt}\n\nRead the full guide (free): {U.format(s=slug, src='facebook')}\n\n{tags}"
    jpgs = sorted(os.path.basename(p) for p in glob.glob(f"{out}/{slug}/{slug}-[0-9][0-9].jpg"))
    assert 2 <= len(jpgs) <= 10, f"{slug}: {len(jpgs)} slides (Instagram aceita 2 a 10)"
    urls = [RAW.format(s=slug, f=f) for f in jpgs]
    data = {"slug": slug, "link_instagram_bio": U.format(s=slug, src="instagram"),
            "instagram_create_carousel_post": {"caption": ig, "image_urls": urls},
            "facebook_create_multi_photo_post": {"message": fb, "photos": [{"image_url": u} for u in urls]}}
    with open(f"{out}/{slug}/windsor.json", "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
    print(slug, len(urls), "slides")


if __name__ == "__main__":
    a = sys.argv[1:]; out = "/tmp/carousel"
    if "--out" in a:
        i = a.index("--out"); out = a[i + 1]; del a[i:i + 2]
    for s in a:
        build(s, out)
