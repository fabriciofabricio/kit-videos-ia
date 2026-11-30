// Entrada própria do vídeo-diálogo: o bundle usa o public/ do projeto (dialogo/<projeto>/render/public), não o app/public (1,3 GB).
import React from "react";
import { Composition, registerRoot } from "remotion";
import { DialogoConspira, DialogoProps } from "./videos/dialogo/DialogoConspira";

const Raiz: React.FC = () => (
  <Composition
    id="DialogoConspira"
    component={DialogoConspira as unknown as React.FC<Record<string, unknown>>}
    width={1080}
    height={1920}
    fps={30}
    durationInFrames={300}
    defaultProps={{} as Record<string, unknown>}
    calculateMetadata={({ props }) => ({ durationInFrames: Math.ceil(((props as unknown as DialogoProps).total || 10) * 30) })}
  />
);

registerRoot(Raiz);
