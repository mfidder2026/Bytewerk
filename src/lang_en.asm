// =====================================================================
//  BYTEWERK - the English texts (src/bytewerk.asm imports this one, or
//  src/lang_nl.asm when built with -define NL: tools/build.py --lang nl).
//  Every text keeps its width: the code prints them blindly. The keys
//  that type an instruction (km) are in tools/lang.py too, for the tests.
// =====================================================================
.label PROGLET = 8              // "PROGRAM A": where the robot's letter goes
.var WS_NAME = "THE WORKSHOP"   // the workshop room's name (the top border)

txtSaving:  .text "SAVING ...      "
opNames:    .text "MOVE   TURN L TURN R GRAB   DROP   IF SEE IF HOLDJUMP   ADD    SUB    IF ZEROWAIT   CALL   BACK   "
opLen:      .byte 0, 4, 6, 6, 4, 4, 6, 7, 4, 3, 3, 7, 4, 4, 4
thingNames: .text "EMPTYWALL CRATERED  BLUE LIFT ROBOT"
.var km = Hashtable()
.eval km.put(36, 1)             // M MOVE
.eval km.put(42, 2)             // L TURN L
.eval km.put(17, 3)             // R TURN R
.eval km.put(26, 4)             // G GRAB
.eval km.put(18, 5)             // D DROP
.eval km.put(13, 6)             // S IF SEE
.eval km.put(29, 7)             // H IF HOLD
.eval km.put(34, 8)             // J JUMP
.eval km.put(10, 9)             // A ADD
.eval km.put(30, 10)            // U SUB
.eval km.put(12, 11)            // Z IF ZERO
.eval km.put(9, 12)             // W WAIT
.eval km.put(20, 13)            // C CALL
.eval km.put(28, 14)            // B BACK
txtProg:    .text "PROGRAM         "
txtHead:    .text "      NOW  PAR  "
txtLines:   .text "LINES "
txtSteps:   .text "STEPS "
txtPuzzle:  .text "PUZZLE     OF 36"
txtBest:    .text "BEST "
medalText:  .text "  -   BRONZESILVER GOLD "
txtHelp:    .text "F1 RUN F3 FAST F5 STEP F7 STOP N P LEVEL"
modeText:   .text "EDIT            "
            .text "RUNNING         "
            .text "RUNNING FAST    "
            .text "STEP BY STEP    "
            .text "SOLVED!         "
            .text "NOT SOLVED      "
            .text "TOO MANY STEPS  "
// the band's texts per mode (modeIdx)
bandEdit0:  .text "TYPE A PROGRAM:  M MOVE  L TURN LEFT  R TURN RIGHT  G GRAB  D DROP  -  "
            .text "DEL DELETE  CRSR UP AND DOWN THE LINE  SHIFT CLR A NEW PROGRAM  -  F1 RUN  -  "
            .text "A JOYSTICK IN PORT 2 WORKS TOO  -  STUCK? ? GIVES A TIP  -  "
            .byte 0
bandEdit1:  .text "NEW: J JUMP GOES ON AT ANOTHER LINE, + AND - CHOOSE IT  -  A LOOP DOES THE SAME WORK AGAIN  -  "
            .text "M MOVE  L TURN LEFT  R TURN RIGHT  G GRAB  D DROP  DEL DELETE  -  "
            .byte 0
bandEdit2:  .text "NEW: S IF SEE AND H IF HOLD: WHEN NOT TRUE, THE NEXT LINE IS SKIPPED  -  + AND - CHOOSE WHAT  -  "
            .text "M MOVE  L R TURN  G GRAB  D DROP  J JUMP  -  "
            .byte 0
bandEdit3:  .text "THE SENSORS ARE OFF IN THIS ROOM: COUNT!  A ADD  U SUB  Z IF ZERO SKIPS THE NEXT LINE "
            .text "WHEN THE COUNT IS NOT 0  -  M MOVE  L R TURN  G GRAB  D DROP  J JUMP  -  "
            .byte 0
bandEdit4:  .text "TWO ROBOTS, TWO PROGRAMS: CRSR RIGHT SWITCHES BETWEEN THEM  -  THEY TAKE TURNS, ONE LINE EACH  -  "
            .text "W WAIT DOES NOTHING  -  ? A TIP  -  "
            .byte 0
bandEdit5:  .text "NEW: C CALL GOES ON AT A LINE, AND B BACK GOES ON AT THE LINE AFTER THE CALL  -  "
            .text "WRITE A PIECE ONCE, CALL IT AS OFTEN AS YOU LIKE  -  + AND - CHOOSE THE LINE  -  "
            .text "EVERY INSTRUCTION WORKS HERE  -  ? A TIP  -  "
            .byte 0
bandRun:    .text "THE ROBOT RUNS YOUR PROGRAM  -  F5 STEP  F7 STOP  -  "
            .byte 0
bandStep:   .text "F5 THE NEXT STEP  -  F1 RUN  F3 FAST  F7 STOP  -  "
            .byte 0
bandSolved: .text "SOLVED!  THE MACHINE HUMS  -  N THE NEXT PUZZLE  F7 BACK TO THE PROGRAM  -  "
            .byte 0
bandBronze: .text "SOLVED!  A BRONZE MEDAL  -  AT MOST PAR LINES AND PAR STEPS GIVES GOLD  -  "
            .text "N THE NEXT PUZZLE  F7 BACK TO THE PROGRAM  -  "
            .byte 0
bandSilver: .text "SOLVED!  A SILVER MEDAL  -  ONE PAR MORE AND IT IS GOLD  -  "
            .text "N THE NEXT PUZZLE  F7 BACK TO THE PROGRAM  -  "
            .byte 0
bandGold:   .text "SOLVED!  GOLD!  THE MACHINE HUMS  -  N THE NEXT PUZZLE  F7 BACK TO THE PROGRAM  -  "
            .byte 0
bandFailed: .text "THE PROGRAM ENDED BUT THE TASK IS NOT DONE  -  F7 BACK TO THE PROGRAM  -  ? OR STICK UP: A TIP  -  "
            .byte 0
bandLong:   .text "TOO MANY STEPS: DOES THE ROBOT RUN IN A CIRCLE?  -  F7 BACK TO THE PROGRAM  -  ? OR STICK UP: A TIP  -  "
            .byte 0
bandDemo:   .text "DEMO  -  A PROGRAM PLAYS THE MACHINE  -  PRESS ANY KEY  -  "
            .byte 0
txtZone:    .text "ZONE  "
txtSpace:   .text "SPACE: TO THE ROOM"
txtSub:     .text "PROGRAM THE MACHINE, ROOM BY ROOM "
txtKeys:    .text "F1 PLAY   F3 HOW TO PLAY   F5 WORKSHOP"
txtTitleName: .text "BYTEWERK                "
txtHelpName: .text "HOW TO PLAY             "
txtEndName: .text "IT IS ALIVE             "
bandCard:   .text "SPACE: ON TO THE ROOM  -  RUN/STOP: THE TITLE  -  "
            .byte 0
bandTitle:  .text "BYTEWERK  -  THE MACHINE NEEDS PROGRAMS, AND EVERY LINE YOU WRITE IS A NOTE IN ITS MUSIC  -  "
            .text "F1 PLAY  F3 HOW TO PLAY  F5 THE WORKSHOP: BUILD YOUR OWN ROOM  -  "
            .text "FIRE ON THE JOYSTICK: PLAY  -  "
            .byte 0
bandHelp:   .text "SPACE: THE NEXT PAGE  -  RUN/STOP: THE TITLE  -  "
            .byte 0
bandEnd:    .text "ALL 36 ROOMS RUN  -  THE MACHINE PLAYS ITS SYMPHONY, AND YOUR PROGRAMS ARE ITS MELODIES  -  SPACE: THE TITLE  -  "
            .byte 0
wsTask1: .text "PUT THE RED CRATES ON THE LIFTS         "
wsTask2: .text "PUT THE BLUE CRATES ON THE LIFTS        "
wsTask3: .text "PUT EVERY CRATE ON A LIFT               "
txtWsKeys:
        .text "THE WORKSHOP    "
        .text "                "
        .text "CRSR   THE CELL "
        .text "W WALL  L LIFT  "
        .text "R RED   B BLUE  "
        .text "SPACE  FLOOR    "
        .text "1 ROBOT A       "
        .text "2 ROBOT B       "
        .text "  AGAIN: IT     "
        .text "  TURNS RIGHT   "
        .text "G THE GOAL      "
        .text "C THE ROOM CODE "
        .text "F1 PROGRAM AND  "
        .text "   TEST IT      "
        .text "N P IN THE ROOM:"
        .text "   BUILD AGAIN  "
        .text "STOP THE TITLE  "
txtWsHead: .text "THE WORKSHOP    "
bandWs: .text "THE WORKSHOP: BUILD A ROOM OF YOUR OWN, THEN WRITE ITS PROGRAM  -  CRSR MOVES, "
        .text "SHIFT CRSR GOES BACK  -  G: WHICH CRATES MUST GO ON A LIFT  -  "
        .text "THE ROOM IS SAVED ON THE DISK WITH YOUR MEDALS  -  "
        .byte 0
bandCode: .text "THE ROOM CODE: WRITE IT DOWN, OR GIVE IT TO A FRIEND  -  TYPE THE CODE OF ANOTHER ROOM AND "
        .text "PRESS RETURN: IT TAKES THE PLACE OF THIS ONE  -  DEL DELETES  -  RUN/STOP BACK  -  "
        .byte 0
bandCodeBad: .text "THAT CODE IS NOT RIGHT: LOOK AT EVERY LETTER AGAIN  -  RUN/STOP BACK  -  "
        .byte 0
txtCodeName: .text "THE ROOM CODE           "
txtCodeThis: .text "THIS ROOM:  "
txtCodeType: .text "TYPE A CODE:"
bandWsNo: .text "NOT YET: NO CRATE OF THE GOAL'S KIND IS OFF A LIFT  -  PRESS G OR PUT ONE IN  -  "
        .byte 0
