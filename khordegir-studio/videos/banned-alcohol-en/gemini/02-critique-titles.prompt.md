You are a ruthless YouTube retention editor and fact-risk reviewer. Below is v1 of the English narration for "Alcohol Was Banned. Here's Why It Backfired." (series "Banned & Backfired", episode 3, after Christmas (ep. 1) and Coffee (ep. 2); episode 4 = "Blue Monday Was Invented by a Travel Agency"). Publish Tue 5 Jan 2027 (week one of Dry January). One [NN · SLIDE] paragraph = one beat. It is 1372 words (~9:30); target 1,450–1,580 words (~10 min). The hook (beats 1–5) must stay 30–40 s.

TASKS
A. Critique with a score /10 and concrete fixes, under: hook, retention (open loops, re-hooks, dead zones; our linter flags that chapters THE POISON, THE SPEAKEASY CITY, THE PART NOBODY TELLS YOU and REPEAL end without an open loop/question beat), pacing, payoff (is "one profession made a fortune, legally" paid off well? is the psychology earned?), fact-risk (flag ANY wording beyond VERIFIED FACTS or ignoring a ⚠ framing), tone (anything AI-written, smug, or preachy about drinking).
B. Exact edits as JSON: {"beat":NN,"action":"replace|insert_after|delete","new_say":str,"why":str}. Inserted beats must use ONLY VERIFIED FACTS and add ~120–200 words total, including a short open-loop/bridge line at the end of each flagged chapter. Keep beats 6–35 words.
C. 5 title options (≤ 60 chars; the first must be the series pattern "Alcohol Was Banned. Here's Why It Backfired."), ranked, one-line reason each.
D. 3 thumbnail concepts built ONLY from: NYC agents pouring liquor into a sewer (B&W photo), Dr Charles Norris portrait (1920), a 1924 whiskey prescription, the 1925 'Speakeasy' painting, NYT front page 1919, the 21st Amendment document, Detroit police at a clandestine brewery. Max 4 words of text, must not repeat the title. Say which to launch.
E. A pinned comment (≤ 280 chars) and 2 Shorts ideas (beat ranges from v1, first-frame caption, title).
Output JSON only: {"score":num,"critique":{"hook":str,"retention":str,"pacing":str,"payoff":str,"fact_risk":[str],"tone":str},"edits":[...],"titles":[{"title":str,"why":str}],"thumbnails":[{"name":str,"image":str,"text":str,"layout":str,"why":str}],"launch_thumbnail":str,"pinned_comment":str,"shorts":[{"beats":str,"caption":str,"title":str}]}

VERIFIED FACTS
# Verified facts — Alcohol Was Banned (Banned & Backfired ep. 3, English channel), 2026-12-14

Only these may be stated as fact in narration, overlays, description or tags. Base: trend report `/workspace/work/en_trends/trend-report.md` §4B, re-checked on 2026-12-14 against the live Wikipedia article "Prohibition in the United States" (https://en.wikipedia.org/wiki/Prohibition_in_the_United_States, ✔ opened, quotes below are from it) and its cited sources.

- A1. **Dates.** The Senate proposed the 18th Amendment on 18 Dec 1917; a 36th state approved it on **16 Jan 1919**; by its terms the country went dry one year later, on **17 Jan 1920**. Ratified by 46 of 48 states. ✔
- A2. **Volstead Act** (National Prohibition Act) passed **28 Oct 1919 over President Woodrow Wilson's veto**; "the federal government lacked resources to enforce it." ✔
- A3. **Drinking itself was never federally illegal.** The amendment banned manufacture, sale and transportation (and importation) of intoxicating liquors. "Private ownership and consumption of alcohol were not made illegal under federal law" (some states and towns were stricter); religious use of wine was permitted; Section 29 of the Volstead Act let households make up to 200 gallons of wine and cider a year from fruit (not beer); many people stockpiled before January 1920. ✔
- A4. **Grape juice** wasn't restricted; left for sixty days it could ferment into ~12% wine; grape juice output quadrupled during Prohibition. ✔
- A5. **Government poisoning.** Industrial alcohol had to be denatured (additives to make it unpalatable or poisonous). Bootleggers hired chemists to remove the additives; the Treasury Department responded by requiring "more deadly poisons", including a mix of methanol, pyridine base and benzene. ✔
- A6. **"At least 10,000 people died from drinking denatured alcohol before Prohibition ended"** (an estimate; say "at least", "an estimated"). ✔
- A7. **Charles Norris**, New York City medical examiner: the government "must be charged with the moral responsibility for the deaths that poisoned liquor causes, although it cannot be held legally responsible"; also "The government knows it is not stopping drinking by putting poison in alcohol". ✔
- A8. **Doctors.** "From 1921 to 1930, doctors earned about **$40 million** for whiskey prescriptions." ⚠ It is $40 MILLION IN EARNINGS — never "40 million prescriptions". Physicians lobbied to repeal the ban on medicinal liquor; Congress held hearings on the medicinal value of beer in 1921. ✔
- A9. **Speakeasies.** "By 1925, there were anywhere from 30,000 to 100,000 speakeasy clubs in New York City alone." ⚠ Always give the RANGE. ✔
- A10. **Crime.** "The highest homicide rate in the United States in the first half of the 20th century occurred during the years of prohibition, decreasing immediately after prohibition ended." ⚠ Causation disputed; national crime statistics before 1930 are poor → never "Prohibition caused the murders". Al Capone operated in Cicero, Illinois. ✔
- A11. **The honest side.** "Rates of liver cirrhosis, alcoholic psychosis, and infant mortality declined during Prohibition"; it reduced liquor consumed, cirrhosis death rates, arrests for public drunkenness. One study: consumption fell at first to about 30% of its pre-Prohibition level, then rose to about 60–70% over the next several years. Long-term effect on consumption is disputed. ✔
- A12. **Wickersham Commission** report, released 7 Jan 1931, documented widespread evasion. ✔
- A13. **Repeal.** 22 Mar 1933: FDR signed the Cullen–Harrison Act (3.2% beer and similar low-alcohol wine). **5 Dec 1933**: the 21st Amendment repealed the 18th — "the only time in American history in which a constitutional amendment was passed for the purpose of repealing another." The Depression and the need for tax revenue were part of the case; Prohibition continued in some states. ✔
- A14. **Reactance (Brehm 1966)** — series callback (as verified for ep. 1/2): when a freedom is threatened, people feel motivated to restore it; in Brehm, Stires, Sensenig & Shaban (1966, Duke) the third-ranked of four records became MORE attractive once it was unavailable. [APA https://dictionary.apa.org/reactance-theory ; https://doi.org/10.1016/0022-1031(66)90086-2]
- A15. **Dry January 2027** is Alcohol Change UK's 15th campaign (https://alcoholchange.org.uk/blog/partner-announcement-2027). 19% of US adults 21+ plan a Dry January 2027 (YouGov-fielded, https://dryatlas.com/articles/dry-january-holiday-alcohol-alternatives/) — trend report §1/§4B.9, not re-opened today → optional, attribute if used.

NOT allowed (unverified or wrong): "40 million prescriptions"; "11 million prescriptions a year" (only a quoted Gastro Obscura estimate); "liquor taxes were 40% of federal revenue"; Vine-Glo bricks; "the cocktail was invented to mask bathtub gin"; "the government knowingly killed 10,000" (the 10,000 is a total estimate of deaths from denatured alcohol, not an intent claim); any claim that Prohibition *caused* the homicide peak; "drinking went up".


V1 NARRATION
[01 · SLIDE] America, the nineteen twenties. The federal government wants people to stop drinking. So it makes the alcohol more poisonous.

[02 · SLIDE] By one estimate, at least ten thousand people died from drinking poisoned industrial alcohol before the ban ended.

[03 · SLIDE] New York's medical examiner said the government must be charged with the moral responsibility for those deaths.

[04 · SLIDE] And here's the strangest part. Drinking alcohol was never a federal crime. (pause)

[05 · SLIDE] So who actually won? One profession made a fortune out of this ban, completely legally. Stay for that one.

[06 · SLIDE] This is Banned and Backfired, episode three. The route: the dry day, the loopholes, the doctors, the poison, the speakeasies, and your own brain.

[07 · SLIDE] Let's start with the day the taps were supposed to run dry. January 17th, 1920.

[08 · SLIDE] A year earlier, on January 16th, 1919, a thirty-sixth state approved the Eighteenth Amendment. By its own terms, the ban began one year later.

[09 · SLIDE] In the end, forty-six of the forty-eight states ratified it. This wasn't a fringe idea. It was a landslide.

[10 · SLIDE] Campaigners had fought for this for decades. To them, alcohol meant drunkenness, violence at home, and corrupt saloon politics.

[11 · SLIDE] The rules came in the Volstead Act. President Woodrow Wilson vetoed it. Congress passed it anyway, on October 28th, 1919.

[12 · SLIDE] One problem, though. The federal government lacked the resources to enforce it.

[13 · SLIDE] And the law itself had holes. Big ones. Some of them were written in on purpose.

[14 · SLIDE] Hole number one is the one almost nobody remembers.

[15 · SLIDE] The amendment banned making, selling and transporting alcohol. Look at what's missing from that list.

[16 · SLIDE] Drinking. Owning. Under federal law, neither was a crime. Some states were stricter, but nationally, your private bottle was fine.

[17 · SLIDE] So in late 1919, before the deadline, a lot of people did the obvious thing. They stockpiled.

[18 · SLIDE] Hole number two: religion. Wine for religious use was still allowed.

[19 · SLIDE] Hole number three was at home. Section twenty-nine of the Volstead Act let a household make up to two hundred gallons of wine and cider a year.

[20 · SLIDE] Wine and cider, from fruit. Not beer. Beer was still out.

[21 · SLIDE] Quick one. True or false? During Prohibition, grape juice was banned too, because it could turn into wine. Three, two, one...

[22 · SLIDE] False. Grape juice wasn't restricted. Leave it for sixty days and it could ferment into wine, around twelve percent alcohol.

[23 · SLIDE] And during Prohibition, America's grape juice output quadrupled. Funny, that.

[24 · SLIDE] But the biggest loophole of all came with a signature and a stamp. Remember that profession I promised you?

[25 · SLIDE] Doctors. Because alcohol was still allowed as medicine.

[26 · SLIDE] Back then, physicians widely prescribed alcohol as a treatment. So the ban split the medical world down the middle.

[27 · SLIDE] In 1921, Congress actually held hearings on the medicinal value of beer.

[28 · SLIDE] And doctors across the country lobbied to repeal the ban as it applied to medicinal liquor.

[29 · SLIDE] Here's the payoff. From 1921 to 1930, doctors earned about forty million dollars from whiskey prescriptions.

[30 · SLIDE] Forty million dollars. Not forty million prescriptions. Forty million dollars, in fees.

[31 · SLIDE] The drinker got a bottle. The doctor got a fee. And the law said: this is fine.

[32 · SLIDE] If you're enjoying Banned and Backfired, this is a great moment to subscribe. Because the next chapter is the dark one.

[33 · SLIDE] If you couldn't get a prescription, there was another source. Industrial alcohol.

[34 · SLIDE] Industrial alcohol, the kind used in factories, had to be denatured. That means adding chemicals to make it unpleasant, or poisonous, to drink.

[35 · SLIDE] Bootleggers had an answer. They hired chemists to take the additives back out.

[36 · SLIDE] And the government's answer to that? Make it deadlier.

[37 · SLIDE] The Treasury Department required manufacturers to add more deadly poisons, including a mix of methanol, pyridine and benzene.

[38 · SLIDE] Think about who drank that. Not the rich man with a doctor. The people who couldn't afford anything better.

[39 · SLIDE] Dr Charles Norris, New York City's first chief medical examiner, saw the bodies. And he said it out loud.

[40 · SLIDE] The government knows it is not stopping drinking by putting poison in alcohol. Yet it continues its poisoning processes.

[41 · SLIDE] Morally responsible, he said, though it cannot be held legally responsible.

[42 · SLIDE] And remember that number. An estimated ten thousand dead, at least. A law meant to protect people, quietly adding to the death toll.

[43 · SLIDE] Meanwhile, in the biggest city in America, the drinking hadn't stopped. It had just moved indoors.

[44 · SLIDE] Guess. How many illegal bars, speakeasies, did New York City have by 1925?

[45 · SLIDE] Anywhere from thirty thousand to a hundred thousand. Nobody knows the exact number. That range is the point.

[46 · SLIDE] When a city can't even count its illegal bars, the ban isn't really running the city.

[47 · SLIDE] Supplying all those bars was big business. A black market grew up, with crime syndicates built to move the alcohol.

[48 · SLIDE] In Cicero, Illinois, just outside Chicago, Al Capone could operate despite the police.

[49 · SLIDE] True or false? Prohibition caused the highest murder rate in American history. Three, two, one...

[50 · SLIDE] Careful. The highest US homicide rate of the early twentieth century did come during Prohibition, and it fell right after. But that's a timing, not a proof.

[51 · SLIDE] National crime statistics before 1930 are poor, and historians still argue about it.

[52 · SLIDE] What's not in dispute is the government's own verdict. In January 1931, the Wickersham Commission's report documented widespread evasion of the law.

[53 · SLIDE] So Prohibition was a total failure, right? Not so fast. This is the part most videos skip.

[54 · SLIDE] During Prohibition, rates of liver cirrhosis, alcoholic psychosis and infant mortality declined. Arrests for public drunkenness fell too.

[55 · SLIDE] One study found that alcohol consumption first fell to about thirty percent of its old level.

[56 · SLIDE] But over the next several years, it climbed back to about sixty or seventy percent.

[57 · SLIDE] So it worked, at first. Then people found the holes.

[58 · SLIDE] Whether it cut drinking in the long run is still disputed. Both things are true. It helped some people's health, and it fed a black market.

[59 · SLIDE] And then the money ran out. The Great Depression hit, and governments badly needed the taxes alcohol used to bring in.

[60 · SLIDE] Support for Prohibition had been falling for years, even among people who'd once backed it.

[61 · SLIDE] March 22nd, 1933: President Franklin Roosevelt signs the Cullen–Harrison Act, and beer at three point two percent is legal again. Then December 5th.

[62 · SLIDE] The Twenty-first Amendment is ratified. Its first line simply cancels the Eighteenth.

[63 · SLIDE] It's still the only time in American history that an amendment was passed to repeal another one.

[64 · SLIDE] Thirteen years, and the country wrote the ban out of the Constitution. Some states, though, stayed dry for longer.

[65 · SLIDE] So why does banning a drink people love tend to send it underground, instead of making it disappear? Two reasons.

[66 · SLIDE] Reason one, you know from this series. Jack Brehm, 1966. Students rated music records.

[67 · SLIDE] When the record they'd ranked third was suddenly unavailable, it got more attractive, not less.

[68 · SLIDE] Brehm called it reactance. When a freedom is threatened, you feel a push to win it back.

[69 · SLIDE] Now scale that up. Not one record. A drink millions of people already enjoyed, taken away by law.

[70 · SLIDE] Reason two is simpler. Demand doesn't vanish because a law says so. It looks for a supplier.

[71 · SLIDE] What the law wanted: no drinking. What it often got: drinking in hidden rooms, from unregulated, sometimes poisoned, supplies.

[72 · SLIDE] Now, the you part. It's January. Maybe you're doing Dry January right now. So here's a question.

[73 · SLIDE] Choosing to stop for a month, and being told you're not allowed. Same drink. Completely different feeling.

[74 · SLIDE] One feels like your own goal. The other feels like a freedom under attack. And reactance only fires for the second one.

[75 · SLIDE] So next time a rule bans something people love, ask: where will it go instead?

[76 · SLIDE] The dry day, the loopholes, the doctors, the poison, the speakeasies, the repeal. Thirteen years, start to finish.

[77 · SLIDE] Christmas was banned, and it came back with a football. Coffee was banned, and it came back with Lloyd's of London. Alcohol was banned, and it came back with a new amendment.

[78 · SLIDE] Your turn. What's something people would never give up, even if it were banned tomorrow? Tell me in the comments.

[79 · SLIDE] And next time, nothing gets banned. Someone invents the saddest day of the year, and it turns out to be a marketing stunt. Banned and Backfired, episode four.
