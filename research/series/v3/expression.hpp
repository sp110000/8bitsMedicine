// Independent emotional cues in seconds. V3 adds eye darts, cheek tension,
// asymmetric inner brows, lip depression and anticipatory speech release.
struct Expression {
 float threat,loss,doubt,lookX,lookY,tension;
 Expression(float t){
  auto rise=[t](float at,float duration){return smooth((t-at)/duration);};
  auto hit=[t](float at,float duration){return bell((t-at)/duration);};
  doubt=.8f*hit(1.96f,.6f)+hit(3.61f,.54f)+hit(13.95f,1.f);
  threat=.75f*hit(17.66f,.88f)+rise(18.68f,.55f)*(1-.54f*rise(20,1))+.49f*rise(22.2f,1.4f);
  loss=hit(5.13f,.42f)*.55f+hit(8.8f,1.1f)+hit(11.44f,.74f);
  tension=hit(3.84f,.21f)+hit(5.2f,.29f)+hit(8.68f,.23f)+hit(11.45f,.43f)+hit(26.84f,.22f);
  lookX=3*rise(1.8f,.09f)-5*rise(3.26f,.1f)+4*rise(5.28f,.09f)-6*rise(8.69f,.13f)
       +5*rise(9.3f,.1f)-3*rise(14.73f,.11f)+6*rise(17.74f,.1f)-6*rise(18.1f,.1f)
       +3*rise(19.05f,.1f)-5*rise(22.1f,.12f)+5*rise(25.55f,.11f);
  lookY=3*hit(1.44f,.27f)+4*hit(5.05f,.5f)+3*hit(8.8f,.35f)-2.5f*hit(11.2f,.75f)+
        2*hit(16.94f,.58f)-3.5f*rise(18.87f,.18f)+2.4f*rise(21,.3f)-2*rise(25.47f,.12f);
 }
};
