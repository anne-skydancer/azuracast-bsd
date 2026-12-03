//! Cancels an owned async child when its owner is cancelled or dropped.
use std::{
    future::Future,
    pin::Pin,
    task::{Context, Poll},
};
#[derive(Debug)]
pub struct OwnedTask<T>(pub tokio::task::JoinHandle<T>);
impl<T> OwnedTask<T> {
    pub fn is_finished(&self) -> bool {
        self.0.is_finished()
    }
}
impl<T> Future for OwnedTask<T> {
    type Output = Result<T, tokio::task::JoinError>;
    fn poll(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output> {
        Pin::new(&mut self.0).poll(cx)
    }
}
impl<T> Drop for OwnedTask<T> {
    fn drop(&mut self) {
        self.0.abort();
    }
}
