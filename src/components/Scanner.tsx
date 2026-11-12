"use client";

import { useEffect, useRef, useState } from "react";
import { BrowserQRCodeReader, type IScannerControls } from "@zxing/browser";

export default function Scanner({
  onRead,
}: {
  onRead: (text: string) => void;
}) {
  const video = useRef<HTMLVideoElement>(null);
  const controls = useRef<IScannerControls | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let disposed = false;
    let found = false;
    const videoElement = video.current;

    if (!videoElement) return;

    const reader = new BrowserQRCodeReader();

    reader
      .decodeFromConstraints(
        { video: { facingMode: "environment" }, audio: false },
        videoElement,
        (result, _error, currentControls) => {
          if (result && !found && !disposed) {
            found = true;
            currentControls.stop();
            controls.current = null;
            onRead(result.getText());
          }
        },
      )
      .then((currentControls) => {
        if (disposed || found) {
          currentControls.stop();
          videoElement.srcObject = null;
          return;
        }

        controls.current = currentControls;
      })
      .catch(() => {
        if (!disposed) {
          setError(
            "No se pudo abrir la cámara. Revise el permiso y utilice HTTPS.",
          );
        }
      });

    return () => {
      disposed = true;
      controls.current?.stop();
      controls.current = null;

      const stream = videoElement.srcObject;
      if (stream instanceof MediaStream) {
        stream.getTracks().forEach((track) => track.stop());
      }

      videoElement.pause();
      videoElement.srcObject = null;
    };
  }, [onRead]);

  return (
    <>
      <video ref={video} muted playsInline />
      {error && <p role="alert">{error}</p>}
    </>
  );
}